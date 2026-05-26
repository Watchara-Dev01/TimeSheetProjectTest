/**
 * Cypress smoke test for Slice 6:
 * Export CSV, data-export request, data-deletion request
 */

describe("Slice 6: Insights, Exports, GDPR", () => {
  it("displays insights page with burn rate cards", () => {
    cy.visit("/insights");
    cy.contains("Insights").should("be.visible");
    cy.contains("Project Alpha").should("be.visible");
    cy.contains("Project Beta").should("be.visible");
  });

  it("shows overrun warning for projects near budget", () => {
    cy.visit("/insights");
    cy.contains("Projected to exceed budget").should("be.visible");
  });

  it("has date range and project filters", () => {
    cy.visit("/insights");
    cy.get('[aria-label="Date range filter"]').should("be.visible");
    cy.get('[aria-label="Project filter"]').should("be.visible");
  });

  it("has export button", () => {
    cy.visit("/insights");
    cy.get('[aria-label="Export report"]').should("be.visible");
  });

  it("shows employee summary table", () => {
    cy.visit("/insights");
    cy.contains("Team Activity Summary").should("be.visible");
    cy.contains("John Doe").should("be.visible");
  });
});
