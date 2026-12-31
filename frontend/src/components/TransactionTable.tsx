import { ArrowUpDown, ChevronLeft, ChevronRight } from "lucide-react";
import type { Transaction, TransactionPage } from "../models/transaction";
import { inr, dateLabel } from "../utils/finance";
import { Status, Empty } from "./UI";
export type SortKey =
  "date" | "amount" | "reference" | "merchant" | "status" | "method";
export function TransactionTable({
  result,
  sort,
  order,
  onSort,
  onPage,
  open,
}: {
  result: TransactionPage;
  sort: SortKey;
  order: "asc" | "desc";
  onSort: (key: SortKey) => void;
  onPage: (page: number) => void;
  open: (t: Transaction) => void;
}) {
  const { items, total, page, page_size } = result;
  const pages = Math.max(1, Math.ceil(total / page_size));
  const columns: [SortKey, string][] = [
    ["merchant", "Merchant"],
    ["reference", "Reference"],
    ["date", "Date"],
    ["method", "Method"],
    ["amount", "Amount"],
    ["status", "Summary"],
  ];
  if (!items.length)
    return (
      <Empty title="No transactions found">
        Try a different reference or clear the filters.
      </Empty>
    );
  return (
    <>
      <p className="table-hint">Scroll the table sideways to see all columns.</p>
      <div
        className="table-scroll"
        role="region"
        aria-label="Transactions table, scroll horizontally on smaller screens"
        tabIndex={0}
      >
        <table>
          <thead>
            <tr>
              {columns.map(([key, label]) => (
                <th
                  key={key}
                  scope="col"
                  className={key === "amount" ? "amount-column" : undefined}
                  aria-sort={
                    sort === key
                      ? order === "asc"
                        ? "ascending"
                        : "descending"
                      : "none"
                  }
                >
                  <button className="sort-button" onClick={() => onSort(key)}>
                    {label}
                    <ArrowUpDown />
                  </button>
                </th>
              ))}
              <th scope="col">
                <span className="sr-only">Details</span>
              </th>
            </tr>
          </thead>
          <tbody>
            {items.map((t) => (
              <tr key={t.id}>
                <td>
                  <strong>{t.merchant}</strong>
                  <span className="payment-caption">Internal simulation</span>
                </td>
                <td className="reference">{t.reference}</td>
                <td className="nowrap">{dateLabel(t.date)}</td>
                <td>{t.method}</td>
                <td className="amount nowrap">{inr(t.amountPaise)}</td>
                <td>
                  <Status transaction={t} />
                  <span className="payment-caption">
                    Payment {t.paymentStatus}
                  </span>
                </td>
                <td>
                  <button
                    className="text-button"
                    onClick={() => open(t)}
                    aria-label={`View ${t.reference}`}
                  >
                    View
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="pagination">
        <span>
          {(page - 1) * page_size + 1}-{Math.min(page * page_size, total)} of{" "}
          {total} transactions
        </span>
        <div>
          <button
            aria-label="Previous page"
            disabled={page <= 1}
            onClick={() => onPage(page - 1)}
          >
            <ChevronLeft />
          </button>
          <span>
            Page {page} of {pages}
          </span>
          <button
            aria-label="Next page"
            disabled={page >= pages}
            onClick={() => onPage(page + 1)}
          >
            <ChevronRight />
          </button>
        </div>
      </div>
    </>
  );
}
