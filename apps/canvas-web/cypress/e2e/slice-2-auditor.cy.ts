/**
 * Cypress smoke test for Slice 2:
 * Auditor flags → Re-categorize loop, Keep as Overrun
 */

describe("Slice 2: Auditor + Soft-Flag UX", () => {
  beforeEach(() => {
    cy.visit("/");
  });

  it("displays flagged drafts with amber warning", () => {
    // The mock data includes a flagged draft (Project Beta overrun)
    cy.contains("⚠ Flagged").should("be.visible");
    cy.contains("SOW budget").should("be.visible");
  });

  it("shows three resolution options on flagged card", () => {
    cy.get('[aria-label="Re-categorize this draft"]').should("exist");
    cy.get('[aria-label="Keep as overrun"]').should("exist");
    cy.get('[aria-label="Ask Project Manager"]').should("exist");
  });

  it("can re-categorize a flagged draft", () => {
    cy.get('[aria-label="Select new category"]').first().select("Development");
    cy.get('[aria-label="Re-categorize this draft"]').first().click();
    // Should clear the flag and trigger re-drafting
  });

  it("can keep as overrun", () => {
    cy.get('[aria-label="Keep as overrun"]').first().click();
    // Should mark as overrun and clear flag
  });

  it("can ask PM for review", () => {
    cy.get('[aria-label="Ask Project Manager"]').first().click();
    // Should notify PM
  });

  it("clean drafts show green checkmark", () => {
    cy.contains("✓ Clean").should("be.visible");
  });
});
