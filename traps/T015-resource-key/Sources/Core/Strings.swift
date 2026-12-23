import Foundation

public func localized(_ key: String) -> String {
    let url = Bundle.module.url(forResource: "strings", withExtension: "json")!
    let table = try! JSONDecoder().decode([String: String].self, from: Data(contentsOf: url))
    return table[key] ?? key
}
