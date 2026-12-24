// 用 macOS Vision 识别图片里的文字（简体中文 + 英文），检查 AI 生成的图里有没有混进字。
// 编译：swiftc -O ocr.swift -o ocr（tools/image/ocr.mjs 会自动编译并缓存）
// 用法：./ocr <图片…>，每张图输出一行 JSON：{"file": 路径, "count": 字数, "text": 识别出的文字}
import Foundation
import ImageIO
import Vision

func json(_ s: String) -> String {
  let d = try! JSONSerialization.data(withJSONObject: [s])
  let a = String(data: d, encoding: .utf8)!
  return String(a.dropFirst().dropLast())
}

for path in CommandLine.arguments.dropFirst() {
  let url = URL(fileURLWithPath: path)
  guard let src = CGImageSourceCreateWithURL(url as CFURL, nil),
        let img = CGImageSourceCreateImageAtIndex(src, 0, nil) else {
    print("{\"file\":\(json(path)),\"error\":\"cannot read image\"}")
    continue
  }
  let req = VNRecognizeTextRequest()
  req.recognitionLevel = .accurate
  req.recognitionLanguages = ["zh-Hans", "en-US"]
  req.usesLanguageCorrection = false
  let handler = VNImageRequestHandler(cgImage: img, options: [:])
  do { try handler.perform([req]) } catch {
    print("{\"file\":\(json(path)),\"error\":\(json(error.localizedDescription))}")
    continue
  }
  let lines = (req.results ?? []).compactMap { $0.topCandidates(1).first }.filter { $0.confidence >= 0.3 }.map { $0.string }
  let text = lines.joined(separator: " ")
  let count = text.filter { !$0.isWhitespace }.count
  print("{\"file\":\(json(path)),\"count\":\(count),\"text\":\(json(text))}")
}
