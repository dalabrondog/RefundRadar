import { createContext } from "react";
import type { User } from "firebase/auth";
import { firebaseAuth } from "../lib/auth";
export const Session = createContext<{ user: User | null; ready: boolean; error: string; admin: boolean }>({ user: null, ready: false, error: "", admin: !firebaseAuth });
