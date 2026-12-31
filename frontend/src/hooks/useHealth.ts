import { useEffect, useState } from "react";
import { api } from "../lib/api";
export function useHealth() {
  const [status, setStatus] = useState<"checking" | "online" | "offline">(
    "checking",
  );
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    api
      .health(controller.signal)
      .then(() => {
        if (!controller.signal.aborted) setStatus("online");
      })
      .catch(() => {
        if (!controller.signal.aborted) setStatus("offline");
      });
    return () => controller.abort();
  }, [attempt]);
  return {
    status,
    reconnect: () => {
      setStatus("checking");
      setAttempt((n) => n + 1);
    },
  };
}
