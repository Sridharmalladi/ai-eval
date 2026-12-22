import { useState } from "react";
import { api } from "./api";

export function Connection({
  connected,
  disabled,
  onConnected,
  onDisconnected,
}: {
  connected: boolean;
  disabled: boolean;
  onConnected: () => Promise<void>;
  onDisconnected: () => void;
}) {
  const [key, setKey] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function connect(event: React.FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api("/connection", { api_key: key });
      setKey("");
      await onConnected();
    } catch (e) {
      setError(
        e instanceof Error
          ? e.message
          : "Could not connect. Check your API key.",
      );
    } finally {
      setBusy(false);
    }
  }
  return (
    <section
      className={`connection-panel ${connected ? "connected" : ""}`}
      aria-label="API connection"
    >
      {connected ? (
        <>
          <div>
            <strong>
              <span className="connected-dot" />
              Connected to OpenRouter
            </strong>
            <p>Choose answer models and a separate reviewer below.</p>
          </div>
          <button
            disabled={disabled || busy}
            onClick={async () => {
              setBusy(true);
              setError("");
              try {
                await api("/connection", undefined, "DELETE");
                onDisconnected();
              } catch (e) {
                setError(
                  e instanceof Error ? e.message : "Could not disconnect",
                );
              } finally {
                setBusy(false);
              }
            }}
          >
            Disconnect
          </button>
        </>
      ) : (
        <>
          <div>
            <h2>Connect your API key once</h2>
            <p>
              Use models through OpenRouter. Your key stays in the backend
              session and is never saved in your browser or evaluation results.
            </p>
          </div>
          <form onSubmit={(event) => void connect(event)}>
            <label htmlFor="api-key">OpenRouter API key</label>
            <div className="key-input">
              <input
                id="api-key"
                type="password"
                autoComplete="off"
                value={key}
                onChange={(e) => setKey(e.target.value)}
                placeholder="Paste your API key"
                maxLength={1024}
                disabled={busy || disabled}
              />
              <button
                className="primary"
                disabled={busy || disabled || !key.trim()}
              >
                {busy ? "Connecting…" : "Connect"}
              </button>
            </div>
          </form>
          <p className="quiet">
            Connecting only validates the key and loads models. Paid calls start
            after you approve an estimate.{" "}
            <a
              href="https://openrouter.ai/keys"
              target="_blank"
              rel="noreferrer"
            >
              Get an OpenRouter key
            </a>
          </p>
        </>
      )}
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
    </section>
  );
}
