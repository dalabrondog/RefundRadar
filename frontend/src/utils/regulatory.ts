import type { FailureContext } from "../models/transaction";
export const failureOptions: Record<
  FailureContext["failure_scenario"],
  string
> = {
  unknown: "Not established",
  beneficiary_not_credited: "Beneficiary account not credited",
  merchant_confirmation_missing: "Merchant confirmation missing",
  cash_not_dispensed: "ATM cash not dispensed",
  ordinary_merchant_refund: "Ordinary merchant refund",
};
export const triState = (value: string) =>
  value === "yes" ? true : value === "no" ? false : null;
