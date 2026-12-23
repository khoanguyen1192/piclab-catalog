import Foundation
import Vision
import AppKit
let root=URL(fileURLWithPath:CommandLine.arguments[1])
let files=try FileManager.default.contentsOfDirectory(at:root.appendingPathComponent("v3/posters"),includingPropertiesForKeys:nil).filter{$0.lastPathComponent.contains("-r7-")}
var hits:[String]=[]
for file in files {
 autoreleasepool {
  let request=VNRecognizeTextRequest()
  request.recognitionLevel = .accurate
  request.usesLanguageCorrection = false
  do {
   try VNImageRequestHandler(url:file,options:[:]).perform([request])
   for observation in request.results ?? [] {
    if let text=observation.topCandidates(1).first?.string, text.range(of:"\\b(muse|scrl)\\b",options:[.regularExpression,.caseInsensitive]) != nil {hits.append(file.lastPathComponent+": "+text)}
   }
  } catch {hits.append("OCR ERROR: "+file.lastPathComponent)}
 }
}
print("Posters scanned: \(files.count); flagged strings: \(hits.count)")
for hit in hits {print(hit)}
