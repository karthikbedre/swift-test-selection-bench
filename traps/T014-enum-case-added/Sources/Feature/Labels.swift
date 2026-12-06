import Core

public func label(_ size: Size) -> String {
    switch size {
    case .small: return "S"
    case .large: return "L"
    @unknown default: return "?"
    }
}

public func allLabels() -> [String] { Size.allCases.map(label) }
