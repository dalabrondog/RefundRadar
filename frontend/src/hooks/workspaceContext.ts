import { createContext } from "react";
import type {
  NewTransaction,
  Transaction,
  WorkspaceSnapshot,
  RefundStatus,
  DisputeStatus,
} from "../models/transaction";
export interface Workspace {
  data: Transaction[];
  snapshot: WorkspaceSnapshot | null;
  revision: number;
  loading: boolean;
  error: string;
  notice: string;
  reload: () => void;
  create: (input: NewTransaction) => Promise<void>;
  reset: (operationId: string) => Promise<void>;
  createRefund: (
    id: string,
    amountPaise: number,
    operationId: string,
  ) => Promise<void>;
  transitionRefund: (
    id: string,
    status: RefundStatus,
    operationId: string,
  ) => Promise<void>;
  createDispute: (
    id: string,
    reason: string,
    operationId: string,
  ) => Promise<void>;
  transitionDispute: (
    id: string,
    status: DisputeStatus,
    operationId: string,
  ) => Promise<void>;
  notify: (message: string) => void;
}
export const WorkspaceContext = createContext<Workspace | null>(null);
