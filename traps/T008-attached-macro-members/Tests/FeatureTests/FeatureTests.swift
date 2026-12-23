import XCTest
@testable import Feature

final class FeatureTests: XCTestCase {
    func testID() {
        XCTAssertEqual(Item().id, "item-A")
    }
}
