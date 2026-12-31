import { useEffect, useRef, useState, type ReactNode } from "react";
import { WorkspaceContext } from "./workspaceContext";
import { transactionService } from "../services/transactions";
import type { WorkspaceSnapshot } from "../models/transaction";
export function WorkspaceProvider({ children }: { children: ReactNode }) {
  const [snapshot, setSnapshot] = useState<WorkspaceSnapshot | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const generation = useRef(0);
  async function load(showLoading = true) {
    const request = ++generation.current;
    if (showLoading) setLoading(true);
    try {
      const next = await transactionService.snapshot();
      if (request === generation.current) {
        setSnapshot(next);
        setError("");
      }
    } catch (error) {
      if (request === generation.current)
        setError(
          error instanceof Error
            ? error.message
            : "Could not load the workspace.",
        );
    } finally {
      if (request === generation.current) setLoading(false);
    }
  }
  useEffect(() => {
    const controller = new AbortController();
    const request = ++generation.current;
    transactionService
      .snapshot(controller.signal)
      .then((next) => {
        if (request === generation.current) {
          setSnapshot(next);
          setError("");
          setLoading(false);
        }
      })
      .catch((error) => {
        if (!controller.signal.aborted && request === generation.current) {
          setError(
            error instanceof Error
              ? error.message
              : "Could not load the workspace.",
          );
          setLoading(false);
        }
      });
    return () => controller.abort();
  }, []);
  useEffect(() => {
    if (!notice) return;
    const timer = setTimeout(() => setNotice(""), 5000);
    return () => clearTimeout(timer);
  }, [notice]);
  async function mutate(action: () => Promise<unknown>, message: string) {
    await action();
    // A successful write is never reported as a failed write if only the refresh fails.
    await load(false);
    setNotice(message);
  }
  return (
    <WorkspaceContext.Provider
      value={{
        data: snapshot?.transactions ?? [],
        snapshot,
        revision: snapshot?.revision ?? 0,
        loading,
        error,
        notice,
        reload: () => {
          void load();
        },
        notify: setNotice,
        create: (input) =>
          mutate(
            () => transactionService.create(input),
            "Simulated transaction created on the backend.",
          ),
        reset: (operationId) =>
          mutate(
            () => transactionService.reset(operationId),
            "Demo workspace reset on the backend.",
          ),
        createRefund: (id, amount, operationId) =>
          mutate(
            () => transactionService.createRefund(id, amount, operationId),
            "Simulated refund requested.",
          ),
        transitionRefund: (id, status, operationId) =>
          mutate(
            () => transactionService.transitionRefund(id, status, operationId),
            "Refund status updated.",
          ),
        createDispute: (id, reason, operationId) =>
          mutate(
            () => transactionService.createDispute(id, reason, operationId),
            "Simulated dispute opened.",
          ),
        transitionDispute: (id, status, operationId) =>
          mutate(
            () => transactionService.transitionDispute(id, status, operationId),
            "Dispute status updated.",
          ),
      }}
    >
      {children}
    </WorkspaceContext.Provider>
  );
}
