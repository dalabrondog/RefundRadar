import { useRef } from "react";
// Reuse an ID for the same payload after a lost response; changed payloads get a new ID.
export function useOperationId() {
  const operation = useRef({ signature: "", id: "" });
  const getId = (payload: unknown) => {
    const signature = JSON.stringify(payload);
    if (operation.current.signature !== signature || !operation.current.id)
      operation.current = { signature, id: crypto.randomUUID() };
    return operation.current.id;
  };
  getId.complete = () => {
    operation.current = { signature: "", id: "" };
  };
  return getId;
}
