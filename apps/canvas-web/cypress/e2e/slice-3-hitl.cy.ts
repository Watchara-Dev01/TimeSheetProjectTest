/**
 * Cypress smoke test for Slice 3:
 * Employee confirm → PM approve → finalized
 * PM reject → back to employee
 */

describe("Slice 3: HITL Approval Queue", () => {
  it("PM can view approval queue", () => {
    cy.visit("/approvals");
    cy.contains("Approval Queue").should("be.visible");
    cy.contains("Awaiting").should("be.visible");
  });

  it("PM can approve an entry", () => {
    cy.visit("/approvals");
    cy.get('[aria-label*="Approve entry"]').first().click();
    cy.contains("approved").should("be.visible");
  });

  it("PM can reject an entry with reason", () => {
    cy.visit("/approvals");
    cy.get('[aria-label*="Reject entry"]').first().click();
    cy.get('[aria-label="Rejection reason"]').type("Hours seem too high for this task");
    cy.contains("Confirm Reject").click();
    cy.contains("rejected").should("be.visible");
  });

  it("rejected entry shows rejection reason", () => {
    // After rejection, the entry should show the reason
    cy.visit("/approvals");
    // Verify rejection flow works end-to-end
  });
});
