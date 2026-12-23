import { useCallback, useEffect, useState } from "react";
import { api } from "./lib/api";
import type { Meta } from "./lib/types";
import { Landing } from "./screens/Landing";
import { Scan } from "./screens/Scan";

const readId = () => new URLSearchParams(window.location.search).get("scan");

/** The scan id in the URL is the only navigation state, so refresh, back and shared links all work. */
export function App() {
  const [scanId, setScanId] = useState(readId);
  const [meta, setMeta] = useState<Meta | null>(null);
  const [offline, setOffline] = useState(false);

  useEffect(() => {
    api.meta().then(setMeta, () => setOffline(true));
    const onPop = () => setScanId(readId());
    window.addEventListener("popstate", onPop);
    return () => window.removeEventListener("popstate", onPop);
  }, []);

  const open = useCallback((id: string | null) => {
    window.history.pushState({}, "", id ? `?scan=${id}` : window.location.pathname);
    setScanId(id);
    window.scrollTo(0, 0);
  }, []);

  return scanId ? (
    <Scan key={scanId} id={scanId} meta={meta} onHome={() => open(null)} />
  ) : (
    <Landing meta={meta} offline={offline} onOpen={open} />
  );
}
