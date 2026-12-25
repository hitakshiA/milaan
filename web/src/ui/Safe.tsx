import { Component, type ReactNode } from "react";
import { Button, Empty } from "./bits";

/** A fault in one screen must not take the whole window with it. The other screens stay usable, and nothing on the server has changed. */
export class Safe extends Component<{ children: ReactNode }, { fault: Error | null }> {
  state = { fault: null as Error | null };
  static getDerivedStateFromError(fault: Error) { return { fault }; }
  render() {
    const { fault } = this.state;
    if (!fault) return this.props.children;
    return (
      <div role="alert" data-state="fault"><Empty title="This screen has a fault">
        <p>It is a mistake in Milaan, not in your papers. Nothing was changed, and everything you saved is still there.</p>
        <div className="flex flex-wrap gap-2.5"><Button variant="primary" onClick={() => location.reload()}>Load it again</Button><Button onClick={() => { location.hash = "#/"; location.reload(); }}>Back to all bills</Button></div>
        <details className="text-[13.5px] text-ink-3"><summary className="cursor-pointer touch:py-3">For whoever looks after Milaan</summary><p className="mt-2 break-words">{fault.name}: {fault.message}</p></details>
      </Empty></div>
    );
  }
}
