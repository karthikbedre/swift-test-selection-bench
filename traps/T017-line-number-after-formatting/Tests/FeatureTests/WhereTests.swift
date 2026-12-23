import XCTest
@testable import Feature

final class WhereTests: XCTestCase {
    func testLocation() {
        XCTAssertEqual(location(), "core.swift:1")
    }
}
