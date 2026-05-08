"use client";

import { useEffect } from "react";

export default function Error({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  useEffect(() => {
    console.error("App Error:", error);
  }, [error]);

  return (
    <div style={{ padding: "40px", fontFamily: "monospace", background: "#111", color: "#fff", minHeight: "100vh" }}>
      <h2 style={{ color: "#ff4444", fontSize: "24px", marginBottom: "16px" }}>Runtime Error Caught</h2>
      <pre style={{ background: "rgba(255,140,0,0.06)", padding: "20px", borderRadius: "8px", overflow: "auto", fontSize: "13px", lineHeight: "1.6", whiteSpace: "pre-wrap", wordBreak: "break-word" }}>
        {error.message}
        {"\n\n"}
        {error.stack}
      </pre>
      <button
        onClick={reset}
        style={{ marginTop: "20px", padding: "12px 24px", background: "#FF8C00", color: "#000", border: "none", borderRadius: "8px", fontWeight: "bold", cursor: "pointer", fontSize: "14px" }}
      >
        Try Again
      </button>
    </div>
  );
}
