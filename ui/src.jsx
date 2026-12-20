import React, { useState, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import { AnimatePresence, motion, MotionConfig } from "framer-motion";
import {
  Vault,
  FilePlus2,
  ScanFace,
  Database,
  ShieldCheck,
  LockKeyhole,
  KeyRound,
  Plus,
  Search,
  ChevronRight,
  ChevronDown,
  RefreshCw,
  Smile,
  Frown,
  Meh,
  Angry,
  Copy,
  Check,
  ArrowLeft,
  ArrowRight,
  Eye,
  EyeOff,
  FileLock2,
  CircleHelp,
  Monitor,
  CheckCircle2,
  LoaderCircle,
  Shield,
  BookOpen,
  AlertCircle,
} from "lucide-react";
import Stack from "./Stack";
import "./style.css";

const send = (type, content) =>
  window.parent.postMessage(
    { isStreamlitMessage: true, type: "streamlit:" + type, ...content },
    location.origin,
  );
const sendValue = (value) =>
  send("setComponentValue", { dataType: "json", value });
const root = createRoot(document.getElementById("root"));
const menu = [
  ["My vault", Vault],
  ["New record", FilePlus2],
  ["Scan studio", ScanFace],
  ["Security guide", BookOpen],
];
const faces = { happy: Smile, neutral: Meh, sad: Frown, angry: Angry };
const tips = {
  happy: "Smile with both corners of your mouth raised.",
  neutral: "Relax your brow and mouth. Keep your eyes open.",
  sad: "Lift your inner brows and turn your mouth down.",
  angry: "Bring your brows together and press your lips closed.",
  surprise: "Raise your brows, widen your eyes and open your mouth.",
};
const title = (s) => (s ? s[0].toUpperCase() + s.slice(1) : "Unknown");
const num = (n) => "#" + String(n).padStart(4, "0");
const iconProps = { size: 19, strokeWidth: 1.8 };
function Face({ name, size = 18 }) {
  const Icon = faces[name] || CircleHelp;
  return name === "surprise" ? (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      stroke="currentColor"
      fill="none"
      strokeWidth="1.8"
      aria-hidden="true"
    >
      <circle cx="12" cy="12" r="10" />
      <path d="M8.5 9v1m7-1v1" strokeLinecap="round" strokeWidth="2.3" />
      <circle cx="12" cy="15.5" r="2.35" />
    </svg>
  ) : (
    <Icon size={size} strokeWidth={1.75} />
  );
}
function CopyButton({ value }) {
  const [label, set] = useState("Copy");
  async function copy() {
    try {
      await navigator.clipboard.writeText(value);
      set("Copied");
    } catch {
      set("Select and copy manually");
    }
    setTimeout(() => set("Copy"), 2500);
  }
  return (
    <button className="secondary" onClick={copy}>
      {label === "Copied" ? <Check /> : <Copy />}
      {label}
    </button>
  );
}
function Choice({
  value,
  choose,
  expressions,
  practice = false,
  disabled = false,
}) {
  return (
    <fieldset disabled={disabled}>
      <legend>{practice ? "Practice expression" : "Unlock expression"}</legend>
      <div className="choices">
        {Object.entries(expressions).map(([id, name]) => (
          <button
            type="button"
            key={id}
            aria-pressed={value == id}
            onClick={() => choose(Number(id))}
          >
            <Face name={name} size={26} />
            {title(name)}
          </button>
        ))}
      </div>
      <p className="hint">{tips[expressions[value]]}</p>
    </fieldset>
  );
}
function CameraBox({ submit, frames }) {
  const frame = useRef(null);
  useEffect(() => {
    function receive(e) {
      if (
        e.origin !== location.origin ||
        e.source !== frame.current?.contentWindow
      )
        return;
      if (e.data?.type === "streamlit:componentReady")
        e.source.postMessage(
          { type: "streamlit:render", args: { frames } },
          location.origin,
        );
      if (e.data?.type === "streamlit:setFrameHeight")
        frame.current.style.height =
          Math.min(680, Number(e.data.height)) + "px";
      if (e.data?.type === "streamlit:setComponentValue") submit(e.data.value);
    }
    window.addEventListener("message", receive);
    return () => window.removeEventListener("message", receive);
  }, [submit, frames]);
  return (
    <iframe
      title="Expression camera"
      ref={frame}
      allow="camera"
      src="./camera.html"
    />
  );
}
function Scores({ scan, match, frames }) {
  return (
    <section className="scores">
      <b>
        {scan.stable
          ? match
            ? "Expression matched"
            : "Expression mismatch"
          : "Unclear expression"}
      </b>
      <p>
        {title(scan.label)} in {scan.votes} of {frames} frames above threshold
      </p>
      {Object.entries(scan.scores)
        .sort((a, b) => b[1] - a[1])
        .map(([name, v]) => (
          <div className="meter" key={name}>
            {title(name)}
            <span>
              <motion.i
                initial={{ width: 0 }}
                animate={{ width: v * 100 + "%" }}
              />
            </span>
            {Math.round(v * 100)}%
          </div>
        ))}
    </section>
  );
}
function Guide({ backend }) {
  return (
    <div className="guide">
      {[
        [
          Database,
          "What gets stored",
          backend +
            " stores encrypted message contents. Record names and expression labels remain visible. Keep sensitive details in the message body.",
        ],
        [
          KeyRound,
          "Keep the key separate",
          "Each record gets a random Fernet key. Save it in your password manager. Lost keys cannot be recovered. Anyone with the key and ciphertext can read the record.",
        ],
        [
          ScanFace,
          "How face scanning works",
          "The local app checks one face across five frames. Hold the expression steadily for one second. A scan matches a visible expression. It cannot prove identity or liveness.",
        ],
        [
          Monitor,
          "Use a trusted computer",
          "This is a single-user vault. Run it on localhost. Camera images go to the Streamlit process for analysis and are never saved to the vault.",
        ],
      ].map(([Icon, name, copy]) => (
        <article key={name}>
          <Icon />
          <h3>{name}</h3>
          <p>{copy}</p>
        </article>
      ))}
    </div>
  );
}
function App({ data, reply }) {
  const { expressions, records, backend, storageError, frames } = data;
  const [page, setPage] = useState(0),
    [q, query] = useState(""),
    [filter, select] = useState("all");
  const [role, choose] = useState(1),
    [current, pick] = useState(null),
    [secret, setSecret] = useState(""),
    [shown, show] = useState(false);
  const [error, warn] = useState(""),
    [result, setResult] = useState(null),
    [pending, setPending] = useState(null);
  const [saved, confirm] = useState(false),
    [generation, reset] = useState(0);
  const request = useRef(null),
    main = useRef(null);
  function go(where, item = null) {
    if (request.current || (page === 6 && !saved)) return;
    setPage(where);
    pick(item);
    setSecret("");
    show(false);
    setResult(null);
    warn("");
    confirm(false);
    choose(1);
    reset((x) => x + 1);
    main.current?.scrollTo(0, 0);
  }
  function run(action, params = {}) {
    if (request.current) return;
    const id = crypto.randomUUID();
    request.current = { id, action };
    setPending(action);
    warn("");
    setResult(null);
    sendValue({ action, id, ...params });
  }
  useEffect(() => {
    if (!reply?.id || reply.id !== request.current?.id) return;
    const { action } = request.current;
    request.current = null;
    setPending(null);
    sendValue(null);
    warn(reply.error || "");
    setResult(reply);
    if (reply.key) {
      setPage(6);
      main.current.scrollTo(0, 0);
    }
    if (reply.message !== undefined) {
      setSecret("");
      setPage(7);
      main.current.scrollTo(0, 0);
    }
    if (
      action === "unlock" &&
      reply.error &&
      reply.scan?.stable &&
      reply.scan.label === expressions[current?.role]
    ) {
      setSecret("");
      setPage(4);
    }
  }, [reply]);
  useEffect(() => {
    if (page !== 7) return;
    if (document.hidden) {
      go(0);
      return;
    }
    const expiry = setTimeout(() => go(0), 60000);
    const hide = () => {
      if (document.hidden) go(0);
    };
    document.addEventListener("visibilitychange", hide);
    return () => {
      clearTimeout(expiry);
      document.removeEventListener("visibilitychange", hide);
    };
  }, [page]);
  const heading =
    menu[page]?.[0] ||
    {
      4: "Unlock record",
      5: "Verify expression",
      6: "Save your key",
      7: "Unlocked record",
    }[page];
  const filtered = records.filter(
    (r) =>
      (filter === "all" || filter == r.role) &&
      [r.name, num(r.id)]
        .join(" ")
        .toLowerCase()
        .includes(q.trim().toLowerCase()),
  );
  const target = expressions[page === 5 ? current?.role : role];
  const blocked = !!pending || (page === 6 && !saved);
  const storage = storageError ? "Unavailable" : "Connected";
  const back = () => go(page === 5 ? 4 : 0, page === 5 ? current : null);
  const warning = error && (
    <div className="alert" role="alert">
      <AlertCircle size={18} />
      {error}
    </div>
  );
  return (
    <div className="shell">
      <aside>
        <div className="brand">
          <div className="emblem">
            <Shield size={33} fill="currentColor" />
            <KeyRound size={17} />
          </div>
          OptiCrypt
        </div>
        <small className="section">Workspace</small>
        <nav>
          {menu.map(([label, Icon], i) => (
            <button
              key={i}
              disabled={blocked}
              aria-current={(page > 3 ? 0 : page) === i ? "page" : undefined}
              onClick={() => go(i)}
            >
              {(page > 3 ? 0 : page) === i && (
                <motion.span
                  className="navbg"
                  layoutId="active"
                  transition={{ type: "spring", stiffness: 430, damping: 38 }}
                />
              )}
              <Icon {...iconProps} />
              <span>{label}</span>
            </button>
          ))}
        </nav>
        <div className="db">
          <div className="square">
            <Database size={20} />
          </div>
          <div>
            <b>{backend} database</b>
            <p>
              <i className={storageError ? "bad" : ""} />
              {storage}
            </p>
          </div>
        </div>
      </aside>
      <main ref={main}>
        <header>
          <div className="crumb">
            <span>Workspace</span>
            <ChevronRight size={15} />
            <b>{heading}</b>
          </div>
          <div className="local">
            <Monitor size={16} />
            Local session
          </div>
        </header>
        <div className="wrap">
          {storageError && (
            <div className="alert">
              <AlertCircle />
              {storageError}
              <button disabled={blocked} onClick={() => run("refresh")}>
                Retry
              </button>
            </div>
          )}
          <AnimatePresence mode="wait" initial={false}>
            <motion.div
              key={page + "-" + generation}
              initial={{ opacity: 0, y: 7 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -5 }}
              transition={{ duration: 0.16 }}
            >
              {page === 0 ? (
                <>
                  <div className="hero">
                    <Stack />
                    <div className="copy">
                      <small>
                        <ShieldCheck size={16} />
                        Encrypted storage
                      </small>
                      <h1>Private vault</h1>
                      <p>
                        Secure your records with a key and a facial expression.
                      </p>
                      <div className="actions">
                        <button
                          className="primary"
                          disabled={blocked || !!storageError}
                          onClick={() => go(1)}
                        >
                          <Plus />
                          New record
                        </button>
                        <button
                          className="ghost"
                          disabled={blocked}
                          onClick={() => go(2)}
                        >
                          <ScanFace />
                          Test scanner
                        </button>
                      </div>
                    </div>
                  </div>
                  <div className="tools">
                    <h2>
                      Encrypted records <span>{records.length}</span>
                    </h2>
                    <div className="inputs">
                      <label className="search">
                        <Search size={17} />
                        <input
                          type="search"
                          aria-label="Search records"
                          placeholder="Search records"
                          value={q}
                          onChange={(e) => query(e.target.value)}
                        />
                      </label>
                      <div className="filter">
                        <select
                          aria-label="Filter by expression"
                          value={filter}
                          onChange={(e) => select(e.target.value)}
                        >
                          <option value="all">All expressions</option>
                          {Object.entries(expressions).map(([id, name]) => (
                            <option value={id} key={id}>
                              {title(name)}
                            </option>
                          ))}
                        </select>
                        <ChevronDown size={15} />
                      </div>
                      <button
                        className="secondary icon"
                        disabled={blocked}
                        aria-label="Refresh records"
                        title="Refresh records"
                        onClick={() => run("refresh")}
                      >
                        <RefreshCw className={pending ? "spin" : ""} />
                      </button>
                    </div>
                  </div>
                  <div className="table">
                    <div className="row labels">
                      <span>Record name</span>
                      <span>Expression</span>
                      <span>Status</span>
                      <span>Access</span>
                    </div>
                    {filtered.map((r) => (
                      <div className="row" key={r.id}>
                        <div className="identity">
                          <div className="square">
                            <FileLock2 size={21} />
                          </div>
                          <div>
                            <b>{r.name}</b>
                            <small>{num(r.id)}</small>
                          </div>
                        </div>
                        <div className="face">
                          <Face name={expressions[r.role]} />
                          {title(expressions[r.role])}
                        </div>
                        <span className="badge">
                          <LockKeyhole size={13} />
                          Locked
                        </span>
                        <button
                          className="secondary"
                          disabled={blocked || !expressions[r.role]}
                          onClick={() => go(4, r)}
                        >
                          Unlock
                          <ArrowRight />
                        </button>
                      </div>
                    ))}
                    {!filtered.length && (
                      <div className="empty">
                        <div className="square">
                          <Vault />
                        </div>
                        <h3>
                          {storageError
                            ? "Database unavailable"
                            : records.length
                              ? "No matching records"
                              : "Your vault is empty"}
                        </h3>
                        {!storageError &&
                          (records.length ? (
                            <button
                              onClick={() => {
                                query("");
                                select("all");
                              }}
                            >
                              Clear filters
                            </button>
                          ) : (
                            <p>
                              Choose New record to encrypt your first message.
                            </p>
                          ))}
                      </div>
                    )}
                  </div>
                  <p className="note">
                    <KeyRound size={16} />
                    Keep each key separate from your database. Lost keys cannot
                    be recovered.
                  </p>
                </>
              ) : (
                <div
                  className={
                    "detail " + ([2, 3, 5].includes(page) ? "wide" : "")
                  }
                >
                  {page !== 6 && (
                    <button className="back" disabled={blocked} onClick={back}>
                      <ArrowLeft />
                      {page === 5 ? "Change key" : "Back to vault"}
                    </button>
                  )}
                  <h1>{heading}</h1>
                  {page === 1 && (
                    <form
                      className="panel"
                      onSubmit={(e) => {
                        e.preventDefault();
                        let f = new FormData(e.target);
                        run("save", {
                          name: f.get("name"),
                          message: f.get("message"),
                          role,
                        });
                      }}
                    >
                      <label>
                        Record name
                        <input
                          name="name"
                          maxLength={120}
                          required
                          placeholder="e.g. Project notes"
                        />
                      </label>
                      <p className="hint">
                        Visible in the record list. Keep private details below.
                      </p>
                      <label>
                        Private content
                        <textarea
                          name="message"
                          maxLength={10000}
                          required
                          placeholder="Enter the text to encrypt…"
                          rows={5}
                          spellCheck={false}
                        />
                      </label>
                      <Choice
                        disabled={blocked}
                        {...{ value: role, choose, expressions }}
                      />
                      {warning}
                      <button
                        type="submit"
                        className="primary"
                        disabled={blocked || !!storageError}
                      >
                        <LockKeyhole />
                        {pending ? "Encrypting…" : "Encrypt and save"}
                      </button>
                    </form>
                  )}
                  {page === 3 && <Guide backend={backend} />}
                  {page === 4 && (
                    <form
                      className="panel"
                      onSubmit={(e) => {
                        e.preventDefault();
                        warn("");
                        setResult(null);
                        show(false);
                        setPage(5);
                      }}
                    >
                      <div className="identity">
                        <div className="square">
                          <FileLock2 />
                        </div>
                        <b>{current.name}</b>
                      </div>
                      <p>
                        Step 1 of 2 · Enter the key you saved for this record.
                      </p>
                      <label htmlFor="key">Decryption key</label>
                      <div className="keyinput">
                        <input
                          id="key"
                          type={shown ? "text" : "password"}
                          autoComplete="off"
                          value={secret}
                          onChange={(e) => setSecret(e.target.value)}
                          maxLength={100}
                          required
                          placeholder="Paste your record key"
                        />
                        <button
                          type="button"
                          aria-label={shown ? "Hide key" : "Show key"}
                          onClick={() => show(!shown)}
                        >
                          {shown ? <EyeOff /> : <Eye />}
                        </button>
                      </div>
                      {warning}
                      <p className="face">
                        <Face name={expressions[current.role]} />
                        Next step · {title(expressions[current.role])}{" "}
                        expression
                      </p>
                      <button className="primary" disabled={!secret.trim()}>
                        Continue to scan
                        <ArrowRight />
                      </button>
                    </form>
                  )}
                  {(page === 2 || page === 5) && (
                    <div className="scan">
                      <div className="panel">
                        <h3>
                          {page === 2
                            ? "Practice a scan"
                            : "Step 2 of 2 · " + current.name}
                        </h3>
                        {page === 2 ? (
                          <Choice
                            practice
                            disabled={blocked}
                            value={role}
                            choose={(n) => {
                              choose(n);
                              setResult(null);
                              warn("");
                            }}
                            expressions={expressions}
                          />
                        ) : (
                          <>
                            <p className="face">
                              <Face name={target} />
                              Show a {target} expression
                            </p>
                            <p>{tips[target]}</p>
                          </>
                        )}
                        {warning}
                        {result?.scan ? (
                          <Scores
                            scan={result.scan}
                            frames={frames}
                            match={result.scan.label === target}
                          />
                        ) : (
                          <p className="hint">
                            Hold the expression for one second. The scanner
                            compares five frames on the local server. Your
                            camera turns off after capture.
                          </p>
                        )}
                      </div>
                      <div className="panel cam">
                        {pending ? (
                          <div className="empty" role="status">
                            <LoaderCircle className="spin" />
                            <h3>Analyzing five frames…</h3>
                          </div>
                        ) : (
                          <CameraBox
                            frames={frames}
                            submit={(images) =>
                              run(page === 2 ? "practice" : "unlock", {
                                frames: images,
                                ...(page === 5
                                  ? { number: current.id, key: secret }
                                  : {}),
                              })
                            }
                          />
                        )}
                      </div>
                    </div>
                  )}
                  {page === 6 && (
                    <div className="panel">
                      <h3 className="success">
                        <CheckCircle2 />
                        Record {num(result.number)} encrypted
                      </h3>
                      <p>
                        This is the only time your key is shown. Save it in a
                        password manager before leaving this page.
                      </p>
                      <div className="keybox">
                        <code>{result.key}</code>
                        <CopyButton value={result.key} />
                      </div>
                      <label className="confirm">
                        <input
                          type="checkbox"
                          checked={saved}
                          onChange={(e) => confirm(e.target.checked)}
                        />
                        I saved my key separately
                      </label>
                      <button
                        className="primary"
                        disabled={!saved}
                        onClick={() => {
                          query("");
                          select("all");
                          go(0);
                        }}
                      >
                        Return to vault
                        <ArrowRight />
                      </button>
                    </div>
                  )}
                  {page === 7 && (
                    <div className="panel">
                      <h3>{current.name}</h3>
                      <pre>{result.message}</pre>
                      <p>Locks in 60 seconds or when you leave this tab.</p>
                      <div className="actions">
                        <button className="primary" onClick={() => go(0)}>
                          <LockKeyhole />
                          Lock now
                        </button>
                        <CopyButton value={result.message} />
                      </div>
                    </div>
                  )}
                </div>
              )}
            </motion.div>
          </AnimatePresence>
        </div>
      </main>
    </div>
  );
}
window.addEventListener("message", (e) => {
  if (
    e.source !== parent ||
    e.origin !== location.origin ||
    e.data?.type !== "streamlit:render"
  )
    return;
  root.render(
    <MotionConfig reducedMotion="user">
      <App {...e.data.args} />
    </MotionConfig>,
  );
});
send("componentReady", { apiVersion: 1 });
send("setFrameHeight", { height: 780 });
