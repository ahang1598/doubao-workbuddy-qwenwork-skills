// 用 macOS 自带的 AVFoundation 把逐帧 JPEG 和 WAV 合成 H.264 + AAC 的 MP4，不需要 ffmpeg。
// 编译：swiftc -O encode.swift -o encode
// 用法：./encode <framesDir> <frameCount> <fps> <audio.wav|-> <out.mp4> [bitrate]
import AVFoundation
import CoreGraphics
import Foundation
import ImageIO

let args = CommandLine.arguments
guard args.count >= 6 else {
  print("usage: encode <framesDir> <frameCount> <fps> <audio.wav|-> <out.mp4> [bitrate]")
  exit(2)
}
let framesDir = URL(fileURLWithPath: args[1])
let frameCount = Int(args[2])!
let fps = Int32(args[3])!
let audioPath = args[4]
let outURL = URL(fileURLWithPath: args[5])
let bitrate = args.count > 6 ? Int(args[6])! : 14_000_000
let width = 1920, height = 1080

try? FileManager.default.removeItem(at: outURL)
let writer = try AVAssetWriter(outputURL: outURL, fileType: .mp4)
writer.shouldOptimizeForNetworkUse = true

let videoInput = AVAssetWriterInput(mediaType: .video, outputSettings: [
  AVVideoCodecKey: AVVideoCodecType.h264,
  AVVideoWidthKey: width,
  AVVideoHeightKey: height,
  AVVideoCompressionPropertiesKey: [
    AVVideoAverageBitRateKey: bitrate,
    AVVideoProfileLevelKey: AVVideoProfileLevelH264HighAutoLevel,
    AVVideoMaxKeyFrameIntervalKey: Int(fps) * 2,
    AVVideoExpectedSourceFrameRateKey: Int(fps),
  ],
  AVVideoColorPropertiesKey: [
    AVVideoColorPrimariesKey: AVVideoColorPrimaries_ITU_R_709_2,
    AVVideoTransferFunctionKey: AVVideoTransferFunction_ITU_R_709_2,
    AVVideoYCbCrMatrixKey: AVVideoYCbCrMatrix_ITU_R_709_2,
  ],
])
videoInput.expectsMediaDataInRealTime = false
let adaptor = AVAssetWriterInputPixelBufferAdaptor(assetWriterInput: videoInput, sourcePixelBufferAttributes: [
  kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA,
  kCVPixelBufferWidthKey as String: width,
  kCVPixelBufferHeightKey as String: height,
  kCVPixelBufferCGImageCompatibilityKey as String: true,
  kCVPixelBufferCGBitmapContextCompatibilityKey as String: true,
])
writer.add(videoInput)

var audioInput: AVAssetWriterInput?
var reader: AVAssetReader?
var readerOutput: AVAssetReaderTrackOutput?
if audioPath != "-" {
  let asset = AVURLAsset(url: URL(fileURLWithPath: audioPath))
  guard let track = asset.tracks(withMediaType: .audio).first else { print("no audio track"); exit(1) }
  let r = try AVAssetReader(asset: asset)
  let out = AVAssetReaderTrackOutput(track: track, outputSettings: [
    AVFormatIDKey: kAudioFormatLinearPCM,
    AVLinearPCMBitDepthKey: 16,
    AVLinearPCMIsFloatKey: false,
    AVLinearPCMIsBigEndianKey: false,
    AVLinearPCMIsNonInterleaved: false,
  ])
  r.add(out)
  let ai = AVAssetWriterInput(mediaType: .audio, outputSettings: [
    AVFormatIDKey: kAudioFormatMPEG4AAC,
    AVSampleRateKey: 48000,
    AVNumberOfChannelsKey: 2,
    AVEncoderBitRateKey: 192_000,
  ])
  ai.expectsMediaDataInRealTime = false
  writer.add(ai)
  audioInput = ai; reader = r; readerOutput = out
}

guard writer.startWriting() else { print("startWriting failed:", writer.error as Any); exit(1) }
writer.startSession(atSourceTime: .zero)
reader?.startReading()

let group = DispatchGroup()
let colorSpace = CGColorSpace(name: CGColorSpace.sRGB)!
var frameIndex = 0
var videoDone = false
group.enter()
videoInput.requestMediaDataWhenReady(on: DispatchQueue(label: "video")) {
  while videoInput.isReadyForMoreMediaData && !videoDone {
    if frameIndex >= frameCount {
      videoInput.markAsFinished(); videoDone = true; group.leave(); return
    }
    autoreleasepool {
      let url = framesDir.appendingPathComponent(String(format: "f_%05d.jpg", frameIndex))
      guard let src = CGImageSourceCreateWithURL(url as CFURL, nil),
            let img = CGImageSourceCreateImageAtIndex(src, 0, nil) else {
        print("missing frame", url.path); exit(1)
      }
      var pb: CVPixelBuffer?
      CVPixelBufferPoolCreatePixelBuffer(nil, adaptor.pixelBufferPool!, &pb)
      guard let buf = pb else { print("no pixel buffer"); exit(1) }
      CVPixelBufferLockBaseAddress(buf, [])
      let ctx = CGContext(data: CVPixelBufferGetBaseAddress(buf), width: width, height: height, bitsPerComponent: 8,
                          bytesPerRow: CVPixelBufferGetBytesPerRow(buf), space: colorSpace,
                          bitmapInfo: CGImageAlphaInfo.premultipliedFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue)!
      ctx.draw(img, in: CGRect(x: 0, y: 0, width: width, height: height))
      CVPixelBufferUnlockBaseAddress(buf, [])
      if !adaptor.append(buf, withPresentationTime: CMTime(value: CMTimeValue(frameIndex), timescale: fps)) {
        print("append failed at", frameIndex, writer.error as Any); exit(1)
      }
      frameIndex += 1
      if frameIndex % 600 == 0 { print("encoded \(frameIndex)/\(frameCount)") }
    }
  }
}
if let ai = audioInput, let ro = readerOutput {
  var audioDone = false
  group.enter()
  ai.requestMediaDataWhenReady(on: DispatchQueue(label: "audio")) {
    while ai.isReadyForMoreMediaData && !audioDone {
      if let sb = ro.copyNextSampleBuffer() {
        ai.append(sb)
      } else {
        ai.markAsFinished(); audioDone = true; group.leave(); return
      }
    }
  }
}
group.wait()
let sem = DispatchSemaphore(value: 0)
writer.finishWriting { sem.signal() }
sem.wait()
if writer.status != .completed { print("failed:", writer.error as Any); exit(1) }
print("OK", outURL.path)
