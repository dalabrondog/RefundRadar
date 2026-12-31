import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Download, Search, X } from "lucide-react";
import { useWorkspace } from "../hooks/useWorkspace";
import {
  methods,
  statuses,
  type Transaction,
  type TransactionPage,
  type TransactionQuery,
} from "../models/transaction";
import { transactionService } from "../services/transactions";
import { TransactionTable, type SortKey } from "../components/TransactionTable";
import { ErrorBox } from "../components/UI";
export function Transactions({ open }: { open: (t: Transaction) => void }) {
  const { revision, notify } = useWorkspace();
  const [params, setParams] = useSearchParams();
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState("");
  const [method, setMethod] = useState("");
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [sort, setSort] = useState<SortKey>("date");
  const [order, setOrder] = useState<"asc" | "desc">("desc");
  const [page, setPage] = useState(1);
  const [result, setResult] = useState<TransactionPage | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const attention = params.get("attention") === "1";
  const invalidDates = !!from && !!to && from > to;
  const filters: TransactionQuery = {
    search: query,
    status,
    method,
    date_from: from,
    date_to: to,
    attention,
    sort,
    order,
    page,
    page_size: 8,
  };
  const key = JSON.stringify(filters);
  useEffect(() => {
    if (invalidDates) return;
    const controller = new AbortController();
    // The async adapter is the only source for table rows, counts and ordering.
    Promise.resolve().then(() => {
      if (!controller.signal.aborted) {
        setBusy(true);
        setError("");
      }
    });
    transactionService
      .list(JSON.parse(key) as TransactionQuery, controller.signal)
      .then((next) => {
        if (!controller.signal.aborted) {
          setResult(next);
          setBusy(false);
        }
      })
      .catch((error) => {
        if (!controller.signal.aborted) {
          setError(
            error instanceof Error
              ? error.message
              : "Could not load transactions.",
          );
          setBusy(false);
        }
      });
    return () => controller.abort();
  }, [key, revision, attempt, invalidDates]);
  function clear() {
    setQuery("");
    setStatus("");
    setMethod("");
    setFrom("");
    setTo("");
    setPage(1);
    setParams({});
  }
  async function download() {
    setExporting(true);
    try {
      await transactionService.exportCsv(filters);
      notify("Matching synthetic transactions exported.");
    } catch (error) {
      setError(error instanceof Error ? error.message : "Export failed.");
    } finally {
      setExporting(false);
    }
  }
  return (
    <section className="panel" aria-busy={busy}>
      <div className="section-head">
        <div>
          <h2>Transaction register</h2>
          <p>Search, filter and export your synthetic payments.</p>
        </div>
        <button
          disabled={busy || exporting || invalidDates || !result?.total}
          onClick={() => {
            void download();
          }}
        >
          <Download />
          {exporting ? "Exporting..." : "Export CSV"}
        </button>
      </div>
      <div className="filters">
        <label className="search-field">
          <span>Reference</span>
          <div>
            <Search />
            <input
              value={query}
              onChange={(e) => {
                setQuery(e.target.value);
                setPage(1);
              }}
              placeholder="Search reference..."
            />
          </div>
        </label>
        <label>
          Status
          <select
            value={status}
            onChange={(e) => {
              setStatus(e.target.value);
              setPage(1);
            }}
          >
            <option value="">All statuses</option>
            {statuses.map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
        </label>
        <label>
          Payment method
          <select
            value={method}
            onChange={(e) => {
              setMethod(e.target.value);
              setPage(1);
            }}
          >
            <option value="">All methods</option>
            {methods.map((m) => (
              <option key={m}>{m}</option>
            ))}
          </select>
        </label>
        <label>
          From date
          <input
            type="date"
            value={from}
            onChange={(e) => {
              setFrom(e.target.value);
              setPage(1);
            }}
          />
        </label>
        <label>
          To date
          <input
            type="date"
            value={to}
            onChange={(e) => {
              setTo(e.target.value);
              setPage(1);
            }}
          />
        </label>
        <button onClick={clear}>
          <X />
          Clear
        </button>
      </div>
      {attention && (
        <p className="filter-note">
          Showing transactions requiring attention.{" "}
          <button
            className="text-button"
            onClick={() => {
              setParams({});
              setPage(1);
            }}
          >
            Show all
          </button>
        </p>
      )}
      {result && <p className="table-state" role="status">{busy ? "Updating transactions..." : `${result.total} matching transactions`}</p>}
      {invalidDates ? (
        <p className="field-error filter-note" role="alert">
          From date must be on or before To date.
        </p>
      ) : error ? (
        <ErrorBox message={error} retry={() => setAttempt((n) => n + 1)} />
      ) : !result ? (
        <div className="loading" role="status">
          Loading transactions...
        </div>
      ) : (
        <TransactionTable
          result={result}
          sort={sort}
          order={order}
          onSort={(key) => {
            setOrder(sort === key && order === "asc" ? "desc" : "asc");
            setSort(key);
            setPage(1);
          }}
          onPage={setPage}
          open={open}
        />
      )}
    </section>
  );
}
