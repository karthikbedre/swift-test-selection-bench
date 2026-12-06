import XCTest
@testable import Feature

final class FeatureTests: XCTestCase {
    func testWelcome() {
        XCTAssertEqual(welcome(), "hello")
    }
}
