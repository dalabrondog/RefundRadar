import { useEffect, useRef, type ReactNode } from "react";
import { X, AlertCircle, Inbox } from "lucide-react";
import type { Transaction } from "../models/transaction";
import { overdue } from "../utils/finance";
export function Status({ transaction: t }: { transaction: Transaction }) {
  const text = overdue(t) ? "Overdue" : t.status;
  return (
    <span className={`status ${text.toLowerCase()}`}>
      <span aria-hidden="true" />
      {text}
    </span>
  );
}
export function Empty({
  title,
  children,
}: {
  title: string;
  children: ReactNode;
}) {
  return (
    <div className="empty">
      <Inbox aria-hidden="true" />
      <h2>{title}</h2>
      <p>{children}</p>
    </div>
  );
}
export function Dialog({
  title,
  children,
  close,
  wide = false,
  closeDisabled = false,
  suspended = false,
}: {
  title: string;
  children: ReactNode;
  close: () => void;
  wide?: boolean;
  closeDisabled?: boolean;
  suspended?: boolean;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const element = ref.current;
    const previous = document.activeElement as HTMLElement;
    return () => {
      element?.close();
      previous?.focus();
    };
  }, []);
  useEffect(() => {
    const element = ref.current;
    if (!suspended) element?.showModal();
    else element?.close();
    return () => element?.close();
  }, [suspended]);
  return (
    <dialog
      ref={ref}
      className={wide ? "dialog wide" : "dialog"}
      aria-labelledby="dialog-title"
      onCancel={(event) => {
        event.preventDefault();
        if (!closeDisabled) close();
      }}
    >
      <div className="dialog-head">
        <h2 id="dialog-title">{title}</h2>
        <button
          className="icon-button"
          onClick={close}
          aria-label="Close dialog"
          disabled={closeDisabled}
        >
          <X />
        </button>
      </div>
      {children}
    </dialog>
  );
}
export function ErrorBox({
  message,
  retry,
  focus = false,
}: {
  message: string;
  retry?: () => void;
  focus?: boolean;
}) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (focus) ref.current?.focus();
  }, [focus, message]);
  return (
    <div className="error-box" role="alert" ref={ref} tabIndex={focus ? -1 : undefined}>
      <AlertCircle aria-hidden="true" />
      <span>{message}</span>
      {retry && <button onClick={retry}>Try again</button>}
    </div>
  );
}
