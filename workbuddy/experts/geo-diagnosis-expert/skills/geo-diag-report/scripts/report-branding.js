'use strict';

// Both report formats use the same approved copy and original QR assets.
var fs = require('fs');
var path = require('path');
var assetsDir = path.join(__dirname, 'assets');

function loadBranding(options) {
  var branding = JSON.parse(fs.readFileSync(path.join(assetsDir, 'branding.json'), 'utf8'));
  if (branding.enabled === false) return { enabled: false };
  var website = new URL(branding.website);
  if (website.protocol !== 'https:' && website.protocol !== 'http:') {
    throw new Error('品牌官网必须使用 http 或 https 地址');
  }
  ['content', 'consultation'].forEach(function(key) {
    var channel = branding[key];
    var imagePath = path.resolve(assetsDir, channel.qrFile);
    if (path.dirname(imagePath) !== assetsDir) throw new Error('二维码必须保存在 scripts/assets 内');
    var extension = path.extname(imagePath).toLowerCase();
    var mimeType = { '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg' }[extension];
    if (!mimeType) throw new Error('二维码仅支持 PNG 或 JPEG 原图');
    var bytes = fs.readFileSync(imagePath);
    channel.qrSrc = options && options.embedImages
      ? 'data:' + mimeType + ';base64,' + bytes.toString('base64')
      : imagePath;
    delete channel.qrFile;
  });
  return branding;
}

module.exports = { loadBranding: loadBranding };
