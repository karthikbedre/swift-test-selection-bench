import XCTest
@testable import Feature

final class LabelsTests: XCTestCase {
    func testAllLabels() {
        XCTAssertEqual(allLabels(), ["S", "L"])
    }
}
