import { useContext } from "react";
import { Session } from "./sessionContext";
export const useSession = () => useContext(Session);
