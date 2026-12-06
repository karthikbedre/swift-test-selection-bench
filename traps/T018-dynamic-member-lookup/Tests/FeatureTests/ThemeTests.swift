import XCTest
import Core
@testable import Feature

final class ThemeTests: XCTestCase {
    func testDefaultTheme() {
        XCTAssertEqual(theme(Settings(values: [:])), "none")
    }
}
