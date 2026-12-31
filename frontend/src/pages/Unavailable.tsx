import { Construction } from "lucide-react";
import { Link } from "react-router-dom";
export function Unavailable({ feature }: { feature: string }) {
  return (
    <section className="panel unavailable">
      <Construction aria-hidden="true" />
      <h2>{feature} is under development</h2>
      <p>
        {feature === "AI Assistant"
          ? "AI assistance is planned for a later phase. You can already check sourced RBI rules and create complaint drafts without AI."
          : "Detailed analytics are planned for a later phase. Overview shows recoveries and outstanding cases from your synthetic workspace."}
      </p>
      <Link className="text-button" to={feature === "AI Assistant" ? "/refunds" : "/"}>
        {feature === "AI Assistant" ? "Open regulatory calculator" : "View workspace overview"}
      </Link>
    </section>
  );
}
