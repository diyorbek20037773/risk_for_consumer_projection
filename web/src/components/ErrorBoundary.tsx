import { Component, type ErrorInfo, type ReactNode } from "react";
import { uz } from "../i18n/uz";

interface State {
  error: Error | null;
}

/** Keeps one broken view from blanking the whole app; offers a reload. */
export default class ErrorBoundary extends Component<{ children: ReactNode; resetKey?: string }, State> {
  state: State = { error: null };

  static getDerivedStateFromError(error: Error): State {
    return { error };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error("View crashed", error, info.componentStack);
  }

  componentDidUpdate(prev: { resetKey?: string }) {
    if (prev.resetKey !== this.props.resetKey && this.state.error) this.setState({ error: null });
  }

  render() {
    if (!this.state.error) return this.props.children;
    return (
      <div role="alert" className="panel mx-auto my-10 max-w-xl p-6">
        <p className="font-semibold text-ink">{uz.common.error}</p>
        <p className="mt-1 text-muted">{uz.common.errorHint}</p>
        <button
          type="button"
          onClick={() => window.location.reload()}
          className="btn-primary mt-4 inline-flex h-11 items-center rounded-md px-4 font-semibold"
        >
          {uz.common.retry}
        </button>
      </div>
    );
  }
}
