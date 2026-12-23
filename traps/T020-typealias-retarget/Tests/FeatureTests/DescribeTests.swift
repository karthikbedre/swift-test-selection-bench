import XCTest
@testable import Feature

final class DescribeTests: XCTestCase {
    func testKind() {
        XCTAssertEqual(identifierKind(), "Int")
    }
}
