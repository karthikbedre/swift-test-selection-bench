import XCTest
@testable import Feature

final class MenuTests: XCTestCase {
    func testMenu() {
        XCTAssertEqual(menu(), "Tea, Coffee")
    }
}
