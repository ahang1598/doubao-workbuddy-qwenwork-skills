'use strict';
// Decode a private copy for validation; the downloaded original remains the attachment.
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const {spawnSync} = require('node:child_process');
const SIPS = '/usr/bin/sips';
const MAX_PIXELS = 4194304;
const fail = code => { throw Object.assign(Error(code), {code, group_guard: true}); };

function available() {
  if (process.platform !== 'darwin') return false;
  try {
    const stat = fs.lstatSync(SIPS);
    fs.accessSync(SIPS, fs.constants.X_OK);
    return stat.isFile() && !stat.isSymbolicLink();
  } catch { return false; }
}

function dimensions(bytes) {
  if (!Buffer.isBuffer(bytes) || bytes.length < 12 || bytes.length > 2097152 ||
      bytes[0] !== 0xff || bytes[1] !== 0xd8 ||
      bytes.at(-2) !== 0xff || bytes.at(-1) !== 0xd9) fail('jpeg_decode_invalid');
  let offset = 2, size = null;
  while (offset < bytes.length - 2) {
    if (bytes[offset++] !== 0xff) fail('jpeg_decode_invalid');
    while (bytes[offset] === 0xff) offset++;
    const marker = bytes[offset++];
    if (marker === undefined || marker === 0 || marker === 0xd8 || marker === 0xd9 ||
        marker === 1 || marker >= 0xd0 && marker <= 0xd7 || offset + 2 > bytes.length) fail('jpeg_decode_invalid');
    const length = bytes.readUInt16BE(offset);
    if (length < 2 || offset + length > bytes.length - 2) fail('jpeg_decode_invalid');
    const isFrame = marker >= 0xc0 && marker <= 0xcf && ![0xc4, 0xc8, 0xcc].includes(marker);
    if (isFrame) {
      if (![0xc0, 0xc1, 0xc2].includes(marker) || length < 11 || size || bytes[offset + 2] !== 8) fail('jpeg_decode_invalid');
      const height = bytes.readUInt16BE(offset + 3), width = bytes.readUInt16BE(offset + 5);
      const components = bytes[offset + 7];
      if (![1, 3, 4].includes(components) || length !== 8 + 3 * components ||
          width < 1 || height < 1 || width > 4096 || height > 4096 || width * height > MAX_PIXELS) fail('jpeg_decode_invalid');
      size = {width, height};
    }
    if (marker === 0xda) {
      if (!size || length < 6 || length !== 6 + 2 * bytes[offset + 2] || offset + length >= bytes.length - 2) fail('jpeg_decode_invalid');
      return size;
    }
    offset += length;
  }
  fail('jpeg_decode_invalid');
}

function decode(bytes, decodePng) {
  const expected = dimensions(bytes);
  if (!available()) fail('jpeg_decoder_unavailable');
  let directory;
  try {
    directory = fs.mkdtempSync(path.join(os.tmpdir(), 'fbs-group-image-'));
    fs.chmodSync(directory, 0o700);
    const input = path.join(directory, 'original.jpg'), output = path.join(directory, 'decoded.png');
    fs.writeFileSync(input, bytes, {flag: 'wx', mode: 0o600});
    const result = spawnSync(SIPS, ['-s', 'format', 'png', input, '--out', output], {
      encoding: 'utf8', timeout: 1800, maxBuffer: 8192, shell: false
    });
    if (result.error || result.signal || result.status !== 0 || result.stderr.trim()) fail('jpeg_decode_invalid');
    const stat = fs.lstatSync(output);
    if (!stat.isFile() || stat.isSymbolicLink() || stat.size < 1 || stat.size > MAX_PIXELS * 8 + 65536) fail('jpeg_decode_invalid');
    const image = fs.readFileSync(output);
    if (image.length !== stat.size) fail('jpeg_decode_invalid');
    const decoded = decodePng(image);
    if (decoded.width !== expected.width || decoded.height !== expected.height || !fs.readFileSync(input).equals(bytes)) fail('jpeg_decode_invalid');
    return {...expected, decoder: 'macos-sips-png-crc-zlib-unfilter'};
  } catch (error) {
    if (error?.code === 'jpeg_decoder_unavailable') throw error;
    fail('jpeg_decode_invalid');
  } finally {
    if (directory) fs.rmSync(directory, {recursive: true, force: true});
  }
}

module.exports = {available, dimensions, decode};
