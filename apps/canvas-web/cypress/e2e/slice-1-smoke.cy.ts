/**
 * Cypress smoke test for Slice 1:
 * Refresh → see drafts → confirm one → verify state change
 */

describe("Slice 1: Manual Refresh → Drafts → Confirm", () => {
  beforeEach(() => {
    // TODO: Mock auth token for Cypress
    cy.visit("/");
  });

  it("displays the greeting state with draft count", () => {
    cy.contains("Good").should("be.visible");
    cy.contains("timesheet draft").should("be.visible");
  });

  it("renders suggestion cards for each draft", () => {
    cy.get('[role="article"]').should("have.length.at.least", 1);
  });

  it("shows AI Summary panel", () => {
    cy.contains("AI Summary").should("be.visible");
    cy.contains("logged").should("be.visible");
  });

  it("can confirm a draft and see confirmed state", () => {
    cy.get('[aria-label="Confirm this draft"]').first().click();
    cy.contains("Confirming...").should("be.visible");
    // After optimistic update
    cy.contains("Confirmed").should("be.visible");
  });

  it("can discard a draft", () => {
    cy.get('[aria-label="Discard this draft"]').first().click();
    // Draft should be removed or marked as discarded
  });

  it("shows agent status indicator during processing", () => {
    // Trigger refresh and check for status indicator
    // TODO: Wire up refresh button to trigger SSE events
  });

  it("displays privacy toggle in sidebar (default ON)", () => {
    cy.get('[aria-label="Toggle Privacy Mode"]')
      .should("be.visible")
      .and("have.attr", "aria-checked", "true");
  });

  it("is responsive on mobile viewport", () => {
    cy.viewport(375, 667);
    // Library should be collapsed (hidden on mobile)
    cy.get("aside").should("not.be.visible");
    // Voice input should still be accessible
    cy.get('[aria-label="Voice input"]').should("be.visible");
  });
});
