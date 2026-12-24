// stdin: JSON [[font, size, text]] -> stdout: JSON [[path, width]]. Uses the fonts installed on macOS.
import Foundation
import CoreText
let input = try JSONSerialization.jsonObject(with: FileHandle.standardInput.readDataToEndOfFile()) as! [[Any]]
func f(_ v: CGFloat) -> String { String(format: "%.1f", Double(v)) }
var out: [[Any]] = []
for item in input {
    let font = CTFontCreateWithName(item[0] as! CFString, CGFloat((item[1] as! NSNumber).doubleValue), nil)
    let text = NSAttributedString(string: item[2] as! String, attributes: [NSAttributedString.Key(kCTFontAttributeName as String): font])
    let line = CTLineCreateWithAttributedString(text)
    var d = ""
    for run in CTLineGetGlyphRuns(line) as! [CTRun] {
        let n = CTRunGetGlyphCount(run)
        var glyphs = [CGGlyph](repeating: 0, count: n), pos = [CGPoint](repeating: .zero, count: n)
        CTRunGetGlyphs(run, CFRange(location: 0, length: 0), &glyphs)
        CTRunGetPositions(run, CFRange(location: 0, length: 0), &pos)
        let attrs = CTRunGetAttributes(run) as NSDictionary
        let used = attrs[kCTFontAttributeName as String] as! CTFont
        for i in 0..<n {
            guard let p = CTFontCreatePathForGlyph(used, glyphs[i], nil) else { continue }
            let o = pos[i]
            func q(_ c: CGPoint) -> String { f(c.x + o.x) + " " + f(-(c.y + o.y)) }
            p.applyWithBlock { e in
                let a = e.pointee.points
                switch e.pointee.type {
                case .moveToPoint: d += "M" + q(a[0])
                case .addLineToPoint: d += "L" + q(a[0])
                case .addQuadCurveToPoint: d += "Q" + q(a[0]) + " " + q(a[1])
                case .addCurveToPoint: d += "C" + q(a[0]) + " " + q(a[1]) + " " + q(a[2])
                case .closeSubpath: d += "Z"
                @unknown default: break
                }
            }
        }
    }
    out.append([d, CTLineGetTypographicBounds(line, nil, nil, nil)])
}
FileHandle.standardOutput.write(try JSONSerialization.data(withJSONObject: out))
