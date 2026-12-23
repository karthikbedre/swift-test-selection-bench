import XCTest
@testable import Feature

final class CacheTests: XCTestCase {
    func testKeyType() {
        XCTAssertEqual(Cache().keyType(), "String")
    }
}
