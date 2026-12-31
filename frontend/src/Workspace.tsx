import { useState, type FormEvent } from "react";
import { Link, useParams } from "react-router-dom";
import {
  ArrowLeft,
  ArrowRight,
  Search,
  Send,
  MessageSquareText,
  ListTree,
} from "lucide-react";
import {
  api,
  useData,
  type Page,
  type Investigation,
  type CaseDetail,
} from "./api";
import { Status, Pager, State } from "./shared";

export function Workspace({ approval = false }: { approval?: boolean }) {
  const [filter, set] = useState({
    q: "",
    status: approval ? "Pending" : "",
    page: "1",
  });
  const { data, ...state } = useData<Page<Investigation>>(
    "/investigations?" + new URLSearchParams(filter),
  );
  return (
    <>
      <div className="title">
        <div>
          <span className="eyebrow">QUALITY / REPORTS</span>
          <h1>{approval ? "Approval" : "8D workspace"}</h1>
        </div>
        {!approval && (
          <Link to="/features">
            Browse sensors <ArrowRight />
          </Link>
        )}
      </div>
      <div className={approval ? "" : "grid workspace"}>
        <section>
          <div className="filters">
            <label className="search">
              <Search />
              <input
                aria-label="Search investigations"
                placeholder="Search title or sensor"
                value={filter.q}
                onChange={(e) =>
                  set({ ...filter, q: e.target.value, page: "1" })
                }
              />
            </label>
            <select
              aria-label="Report status"
              value={filter.status}
              onChange={(e) =>
                set({ ...filter, status: e.target.value, page: "1" })
              }
            >
              <option value="">All statuses</option>
              {["Draft", "Pending", "Rejected", "Closed"].map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>
          </div>
          {!data ? (
            <State {...state} />
          ) : (
            <>
              {" "}
              {data.items.map((c) => (
                <Link className="case" key={c.id} to={"/workspace/" + c.id}>
                  <div>
                    <small>
                      INV-{c.id} · {c.sensor} ·{" "}
                      {new Date(c.created_at).toLocaleDateString()}
                    </small>
                    <h3>{c.title}</h3>
                  </div>
                  <Status value={c.status} />
                  <ArrowRight />
                </Link>
              ))}
              {!data.total && <p>No investigations match this view.</p>}
              <Pager
                total={data.total}
                page={Number(filter.page)}
                set={(p) => set({ ...filter, page: String(p) })}
              />
            </>
          )}
        </section>
        {!approval && <Chat />}
      </div>
    </>
  );
}

function Chat() {
  const [messages, add] = useState<
    { q: string; answer: string; sources: string[] }[]
  >([]);
  const [q, set] = useState(""),
    [waiting, busy] = useState(false);
  async function ask(e: FormEvent) {
    e.preventDefault();
    busy(true);
    try {
      const reply = await api<{ answer: string; sources: string[] }>("/chat", {
        question: q,
      });
      add([{ q, ...reply }, ...messages]);
      set("");
    } catch (err) {
      add([{ q, answer: (err as Error).message, sources: [] }, ...messages]);
    } finally {
      busy(false);
    }
  }
  return (
    <section>
      <h2>
        <MessageSquareText /> Engineering assistant
      </h2>
      <p>Ask about 8D, FMEA, containment or the top signals.</p>
      <form onSubmit={ask} className="ask">
        <input
          value={q}
          onChange={(e) => set(e.target.value)}
          aria-label="Question"
          required
          maxLength={500}
          placeholder="What belongs in D3?"
        />
        <button
          className="primary"
          aria-label="Send question"
          disabled={waiting || !q.trim()}
        >
          <Send />
        </button>
      </form>
      <div aria-live="polite">
        {waiting && <p>Checking sources…</p>}
        {messages.map((m, i) => (
          <article className="bubble" key={i}>
            <b>{m.q}</b>
            <p>{m.answer}</p>
            {m.sources.map((s) => (
              <small key={s}>{s}</small>
            ))}
          </article>
        ))}
      </div>
    </section>
  );
}

const names = [
  "Team",
  "Problem description",
  "Interim containment",
  "Root cause analysis",
  "Corrective action",
  "Verification",
  "Prevention",
  "Closure and recognition",
];
export function Detail({ manager }: { manager: boolean }) {
  const { id } = useParams();
  const { data, ...state } = useData<CaseDetail>("/investigations/" + id);
  const [error, fail] = useState("");
  if (!data) return <State {...state} />;
  return (
    <>
      <Link to="/workspace">
        <ArrowLeft /> 8D workspace
      </Link>
      <div className="title">
        <div>
          <span className="eyebrow">
            INV-{id} / {data.sensor}
          </span>
          <h1>{data.title}</h1>
        </div>
        <Status value={data.status} />
      </div>
      {error && (
        <div className="notice" role="alert">
          {error}
        </div>
      )}
      <div className="grid workspace">
        <Report
          data={data}
          manager={manager}
          reload={state.reload}
          fail={fail}
        />
        <aside>
          <Chat />
          <section>
            <h2>
              <ListTree /> Agent trace
            </h2>
            {!data.runs.length && (
              <p>Generate a draft to inspect tool calls.</p>
            )}
            {data.runs.map((r) => (
              <article key={r.id}>
                <p>
                  Run {r.id} · {r.recommendation}
                </p>
                {r.trace.map((step, i) => (
                  <details key={i}>
                    <summary>
                      {i + 1}. {step.tool || step.error}
                    </summary>
                    <pre>{JSON.stringify(step, null, 2)}</pre>
                  </details>
                ))}
              </article>
            ))}
          </section>
          <section>
            <h2>Audit history</h2>
            {data.audit.map((a, i) => (
              <article key={i} className="bubble">
                <b>
                  {a.action} · {a.username}
                </b>
                <small>{new Date(a.created_at).toLocaleString()}</small>
                {a.note && <p>{a.note}</p>}
              </article>
            ))}
          </section>
        </aside>
      </div>
    </>
  );
}

function Report({
  data,
  manager,
  reload,
  fail,
}: {
  data: CaseDetail;
  manager: boolean;
  reload: () => void;
  fail: (m: string) => void;
}) {
  const [sections, update] = useState(data.report?.sections || {});
  const [note, set] = useState(""),
    [pending, wait] = useState("");
  const editable = !manager && ["Draft", "Rejected"].includes(data.status);
  const dirty =
    JSON.stringify(sections) !== JSON.stringify(data.report?.sections);
  async function act(action: string) {
    wait(action);
    fail("");
    try {
      const base = "/reports/" + data.id;
      if (action === "save" || (action === "submit" && dirty))
        await api(base, { sections, revision: data.report?.revision }, "PUT");
      if (action !== "save") await api(base + "/" + action, { note });
      reload();
    } catch (err) {
      fail((err as Error).message);
      if (action === "draft") reload();
      window.scrollTo(0, 0);
    } finally {
      wait("");
    }
  }
  return (
    <section>
      <div className="row">
        <h2>8D report</h2>
        {data.report && <small>Revision {data.report.revision}</small>}
      </div>
      <p>
        {data.sensor} · Rank {data.evidence.rank} · Standardized difference{" "}
        {data.evidence.score?.toFixed(4)}
      </p>
      {!data.report ? (
        <>
          {editable ? (
            <button
              className="primary"
              disabled={!!pending}
              onClick={() => act("draft")}
            >
              {pending ? "Gathering evidence…" : "Generate 8D draft"}
            </button>
          ) : (
            <p>Awaiting engineer draft.</p>
          )}
        </>
      ) : (
        <>
          <div className="sources">
            {data.report.sources.map((s) => (
              <small key={s}>{s}</small>
            ))}
          </div>
          {data.status === "Rejected" && (
            <p className="notice">{data.audit.at(-1)?.note}</p>
          )}
          {names.map((label, i) => {
            const key = "D" + (i + 1);
            return (
              <div key={key} className="discipline">
                <h3>
                  {key} · {label}
                </h3>
                {editable ? (
                  <textarea
                    aria-label={label}
                    rows={5}
                    maxLength={4000}
                    value={sections[key]}
                    disabled={!!pending}
                    onChange={(e) =>
                      update({ ...sections, [key]: e.target.value })
                    }
                  />
                ) : (
                  <p>{sections[key]}</p>
                )}
              </div>
            );
          })}
          {editable && (
            <div className="actions">
              <button
                disabled={!!pending || (!dirty && data.status === "Draft")}
                onClick={() => act("save")}
              >
                Save draft
              </button>
              <button
                className="primary"
                disabled={!!pending}
                onClick={() => act("submit")}
              >
                Submit for approval
              </button>
            </div>
          )}
          {manager && data.status === "Pending" && (
            <>
              <label>
                Review note
                <textarea
                  value={note}
                  onChange={(e) => set(e.target.value)}
                  placeholder="Required for rejection"
                  maxLength={1000}
                />
              </label>
              <div className="actions">
                <button
                  disabled={!!pending || !note.trim()}
                  onClick={() => act("reject")}
                >
                  Reject
                </button>
                <button
                  className="primary"
                  disabled={!!pending}
                  onClick={() => act("approve")}
                >
                  Approve and close
                </button>
              </div>
            </>
          )}
        </>
      )}
    </section>
  );
}
