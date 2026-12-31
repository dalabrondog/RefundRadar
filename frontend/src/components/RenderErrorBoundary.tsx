import { Component, type ErrorInfo, type ReactNode } from "react";

export class RenderErrorBoundary extends Component<
  { children: ReactNode },
  { failed: boolean }
> {
  state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error("RefundRadar could not render", error, info.componentStack);
  }

  render() {
    if (this.state.failed) {
      return (
        <main>
          <section className="panel unavailable" role="alert">
            <h1>RefundRadar could not load</h1>
            <p>
              A rendering error interrupted the workspace. Reload to start a
              fresh browser session. Stored records are unchanged.
            </p>
            <button
              className="primary"
              onClick={() => window.location.reload()}
            >
              Reload workspace
            </button>
          </section>
        </main>
      );
    }
    return this.props.children;
  }
}
