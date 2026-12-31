import { beforeEach, afterEach, it, expect, vi } from "vitest";
import {
  render,
  screen,
  waitFor,
  cleanup,
} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { WorkspaceProvider } from "./hooks/WorkspaceProvider";
import { useWorkspace } from "./hooks/useWorkspace";
import { RegulatoryAssessment } from "./components/RegulatoryAssessment";
import { RegulatoryCalculator } from "./components/RegulatoryCalculator";
import { EscalationAssessment } from "./components/EscalationAssessment";
import { NewTransaction } from "./components/NewTransaction";
import fixture from "./test/fixtures/workspace.json";
import regulatory from "./test/fixtures/regulatory.json";
let mode: "supported" | "manual" = "supported";
let fail = false;
const json = (value: unknown, status = 200) =>
  new Response(JSON.stringify(value), {
    status,
    headers: { "Content-Type": "application/json" },
  });
beforeEach(() => {
  mode = "supported";
  fail = false;
  vi.stubGlobal(
    "fetch",
    vi.fn(async (resource: string, init?: RequestInit) => {
      const path = new URL(resource).pathname.replace("/api/v1", "");
      if (path === "/workspace") return json(fixture);
      if (fail) throw new Error("offline");
      if (path === "/regulatory/sources") return json(regulatory.sources);
      if (path === "/regulatory/rules") return json(regulatory.rules);
      if (path.includes("/evaluation")) return json(regulatory[mode]);
      if (path === "/regulatory/compensation") return json(regulatory[mode]);
      if (path.endsWith("/complaint-draft"))
        return json({
          transaction_id: "demo-5",
          text: "SYNTHETIC COMPLAINT: review transaction DEMO-123. Nothing sent.",
          evaluation: regulatory[mode],
          generated_for_date: "2026-12-20",
          sent: false,
        });
      if (path === "/regulatory/escalation") return json(regulatory.escalation);
      if (path === "/transactions" && init?.method === "POST")
        return json(fixture.transactions[0], 201);
      throw new Error("Unexpected test request " + path);
    }),
  );
  HTMLDialogElement.prototype.showModal = function () {
    this.setAttribute("open", "");
  };
  HTMLDialogElement.prototype.close = function () {
    this.removeAttribute("open");
  };
  URL.createObjectURL = vi.fn(() => "blob:draft");
  URL.revokeObjectURL = vi.fn();
});
afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});
function Ready({ children }: { children: ReactNode }) {
  const { snapshot } = useWorkspace();
  return snapshot ? children : null;
}
function renderReady(child: ReactNode) {
  render(
    <WorkspaceProvider>
      <Ready>{child}</Ready>
    </WorkspaceProvider>,
  );
}

it("displays the backend deadline, paise estimate, explanation and official link", async () => {
  renderReady(<RegulatoryAssessment transactionId="demo-5" />);
  expect(
    await screen.findByText("Regulatory assessment: supported"),
  ).toBeTruthy();
  expect(screen.getByText("\u20b9100.00")).toBeTruthy();
  expect(screen.getByText("19 Dec 2026")).toBeTruthy();
  expect(
    screen
      .getByRole("link", { name: /Official RBI source/ })
      .getAttribute("href"),
  ).toContain("Id=11693");
  expect(screen.getByText(/Overdue days =/)).toBeTruthy();
});
it("never shows fabricated zero compensation for missing or unsupported facts", async () => {
  mode = "manual";
  renderReady(<RegulatoryAssessment transactionId="demo-5" />);
  expect(
    await screen.findByText("Regulatory assessment: manual review"),
  ).toBeTruthy();
  expect(screen.getByText("Not estimated")).toBeTruthy();
  expect(screen.queryByText("\u20b90.00")).toBeNull();
});
it("updates the assessment date through the typed API", async () => {
  const user = userEvent.setup();
  renderReady(<RegulatoryAssessment transactionId="demo-5" />);
  await screen.findByText("Regulatory assessment: supported");
  await user.clear(screen.getByLabelText("Regulatory assessment date"));
  await user.type(
    screen.getByLabelText("Regulatory assessment date"),
    "2026-12-21",
  );
  await waitFor(() =>
    expect(
      vi
        .mocked(fetch)
        .mock.calls.some(([url]) =>
          String(url).endsWith("evaluation?as_of=2026-12-21"),
        ),
    ).toBe(true),
  );
});
it("generates an editable draft, copies edited text and downloads without sending", async () => {
  const user = userEvent.setup();
  renderReady(<RegulatoryAssessment transactionId="demo-5" />);
  await screen.findByText("Regulatory assessment: supported");
  await user.click(
    screen.getByRole("button", { name: "Generate complaint draft" }),
  );
  const draft = await screen.findByLabelText(
    "Editable synthetic complaint draft",
  );
  await user.clear(draft);
  await user.type(draft, "Edited synthetic complaint");
  await user.click(screen.getByRole("button", { name: "Copy draft" }));
  expect(await screen.findByText("Complaint draft copied.")).toBeTruthy();
  expect(await navigator.clipboard.readText()).toBe(
    "Edited synthetic complaint",
  );
  vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
  await user.click(screen.getByRole("button", { name: "Download draft" }));
  expect(URL.createObjectURL).toHaveBeenCalled();
  expect(
    vi.mocked(fetch).mock.calls.filter(([, init]) => init?.method === "POST"),
  ).toHaveLength(1);
});
it("shows a failed assessment and retries without a successful fallback", async () => {
  const user = userEvent.setup();
  fail = true;
  renderReady(<RegulatoryAssessment transactionId="demo-5" />);
  expect(await screen.findByRole("alert")).toBeTruthy();
  expect(screen.queryByText("\u20b9100.00")).toBeNull();
  fail = false;
  await user.click(screen.getByRole("button", { name: "Try again" }));
  expect(
    await screen.findByText("Regulatory assessment: supported"),
  ).toBeTruthy();
});
it("sends calculator facts and integer paise without changing the ledger", async () => {
  const user = userEvent.setup();
  renderReady(<RegulatoryCalculator />);
  await user.click(
    await screen.findByText("Regulatory calculator and verified sources"),
  );
  await user.selectOptions(
    screen.getByLabelText("Precise failure"),
    "beneficiary_not_credited",
  );
  await user.selectOptions(
    screen.getByLabelText("Domestic transaction?"),
    "yes",
  );
  await user.selectOptions(
    screen.getByLabelText("Failure attributable to customer?"),
    "no",
  );
  await user.click(
    screen.getByRole("button", { name: "Calculate regulatory estimate" }),
  );
  expect(
    await screen.findByText("Regulatory assessment: supported"),
  ).toBeTruthy();
  const calls = vi
    .mocked(fetch)
    .mock.calls.filter(
      ([url, init]) =>
        String(url).endsWith("/regulatory/compensation") &&
        init?.method === "POST",
    );
  const body = JSON.parse(String(calls[0][1]?.body));
  expect(body).toMatchObject({
    amount_paise: 100000,
    debited_paise: 100000,
    facts: {
      domestic: true,
      customer_fault: false,
      failure_scenario: "beneficiary_not_credited",
    },
  });
  expect(
    vi
      .mocked(fetch)
      .mock.calls.some(
        ([url, init]) =>
          String(url).endsWith("/transactions") && init?.method === "POST",
      ),
  ).toBe(false);
});
it("validates calculator amounts and requires a full reversal timestamp", async () => {
  const user = userEvent.setup();
  renderReady(<RegulatoryCalculator />);
  await user.click(
    await screen.findByText("Regulatory calculator and verified sources"),
  );
  const amount = screen.getByLabelText("Calculator payment amount (INR)");
  await user.clear(amount);
  await user.type(amount, "1.001");
  await user.click(
    screen.getByRole("button", { name: "Calculate regulatory estimate" }),
  );
  expect(await screen.findByRole("alert")).toBeTruthy();
  await user.clear(amount);
  await user.type(amount, "1000");
  await user.selectOptions(
    screen.getByLabelText("Resolution evidence"),
    "full_reversal",
  );
  await user.click(
    screen.getByRole("button", { name: "Calculate regulatory estimate" }),
  );
  expect(screen.getByRole("alert").textContent).toContain("full-reversal time");
  expect(
    vi
      .mocked(fetch)
      .mock.calls.some(([url]) =>
        String(url).endsWith("/regulatory/compensation"),
      ),
  ).toBe(false);
});
it("shows partial-refund review results without inventing compensation", async () => {
  const user = userEvent.setup();
  mode = "manual";
  renderReady(<RegulatoryCalculator />);
  await user.click(
    await screen.findByText("Regulatory calculator and verified sources"),
  );
  await user.selectOptions(
    screen.getByLabelText("Resolution evidence"),
    "partial",
  );
  await user.click(
    screen.getByRole("button", { name: "Calculate regulatory estimate" }),
  );
  expect(await screen.findByText("Not estimated")).toBeTruthy();
});
it("lists versioned official source metadata", async () => {
  const user = userEvent.setup();
  renderReady(<RegulatoryCalculator />);
  await user.click(
    await screen.findByText("Regulatory calculator and verified sources"),
  );
  await user.click(screen.getByText("Verified rule and source register"));
  expect(
    await screen.findByRole("link", {
      name: "Digital Payments - Customer Protection Directions, 2026",
    }),
  ).toBeTruthy();
  expect(screen.getByText(/upi-p2p-2019/)).toBeTruthy();
  expect(screen.getByText(/upi-p2p-2026/)).toBeTruthy();
});
it("provides escalation guidance without automatic eligibility or submission", async () => {
  const user = userEvent.setup();
  renderReady(<EscalationAssessment />);
  await user.click(
    await screen.findByText("Grievance escalation timing check"),
  );
  await user.click(
    screen.getByRole("button", { name: "Assess escalation timing" }),
  );
  expect(await screen.findByText("contact entity first")).toBeTruthy();
  expect(
    screen
      .getByRole("link", { name: "RBI CMS portal (manual use)" })
      .getAttribute("href"),
  ).toBe("https://cms.rbi.org.in");
  expect(
    vi
      .mocked(fetch)
      .mock.calls.some(([url]) => String(url).includes("cms.rbi.org.in")),
  ).toBe(false);
});
it("submits verified longer-period and maintainability declarations as booleans", async () => {
  const user = userEvent.setup();
  renderReady(<EscalationAssessment />);
  await user.click(
    await screen.findByText("Grievance escalation timing check"),
  );
  await user.type(
    screen.getByLabelText("Entity received complaint on"),
    "2026-11-01",
  );
  await user.selectOptions(
    screen.getByLabelText("Longer response periods checked?"),
    "yes",
  );
  await user.selectOptions(
    screen.getByLabelText("Entity coverage under Scheme confirmed?"),
    "yes",
  );
  await user.click(
    screen.getByRole("button", { name: "Assess escalation timing" }),
  );
  await screen.findByText("contact entity first");
  const request = vi
    .mocked(fetch)
    .mock.calls.find(([url]) => String(url).endsWith("/regulatory/escalation"));
  expect(JSON.parse(String(request?.[1]?.body))).toMatchObject({
    complaint_received_on: "2026-11-01",
    applicable_response_days: 30,
    response_period_checked: true,
    entity_covered: true,
  });
});
it("creates failed-payment records with explicit synthetic failure facts", async () => {
  const user = userEvent.setup();
  const close = vi.fn();
  renderReady(<NewTransaction close={close} />);
  await user.type(
    await screen.findByLabelText("Transaction reference"),
    "RULE-DEMO-123",
  );
  await user.type(screen.getByLabelText("Merchant"), "Synthetic shop");
  await user.type(screen.getByLabelText("Amount (INR)"), "100");
  await user.selectOptions(
    screen.getByLabelText("Simulation scenario"),
    "failed_with_debit",
  );
  await user.selectOptions(
    screen.getByLabelText("Failure description"),
    "beneficiary_not_credited",
  );
  await user.selectOptions(screen.getByLabelText("Domestic payment"), "yes");
  await user.selectOptions(
    screen.getByLabelText("Customer-caused failure"),
    "no",
  );
  await user.click(
    screen.getByRole("button", { name: "Create demo transaction" }),
  );
  await waitFor(() => expect(close).toHaveBeenCalled());
  const request = vi
    .mocked(fetch)
    .mock.calls.find(
      ([url, init]) =>
        String(url).endsWith("/transactions") && init?.method === "POST",
    );
  expect(JSON.parse(String(request?.[1]?.body)).failure_context).toEqual({
    failure_scenario: "beneficiary_not_credited",
    domestic: true,
    customer_fault: false,
  });
});
