import Foundation
import LiToCore

func require(_ condition: @autoclosure () -> Bool, _ message: String) {
    if !condition() {
        FileHandle.standardError.write((message + "\n").data(using: .utf8)!)
        Foundation.exit(1)
    }
}

let envelope = LiToCommandEnvelope<LiToGeneratePayload>.generateAsset(inputPaths: ["/tmp/input.png"])
let data = try JSONEncoder().encode(envelope)
let object = try JSONSerialization.jsonObject(with: data) as? [String: Any]
require(object?["api_version"] as? String == "1.0", "api_version mismatch")
require(object?["command"] as? String == "generate.3d_asset", "command mismatch")
let payload = object?["payload"] as? [String: Any]
require(payload?["output_format"] as? String == "ply", "output_format mismatch")
require(payload?["mint_as_card"] as? Bool == true, "mint_as_card mismatch")
print("PASS LiToCoreSchemaCheck")
