import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import {
  ResponsiveContainer,
  CartesianGrid,
  AreaChart,
  Area,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  ArrowUpRight,
  CalendarDays,
  CircleCheck,
  CircleAlert,
  Boxes,
  Percent,
  ArrowRight,
  Search,
} from "lucide-react";
import {
  useData,
  api,
  type Summary,
  type Page,
  type Feature,
  type Investigation,
} from "./api";
import { day, number, Pager, State } from "./shared";

function TopSignals() {
  const { data, ...state } = useData<Page<Feature>>(
    "/features/ranking?group=ranked&size=5",
  );
  return (
    <section>
      <div className="row">
        <h2>Top signals</h2>
        <Link to="/features">
          View all <ArrowRight />
        </Link>
      </div>
      <p>Standardized mean difference</p>
      {!data ? (
        <State {...state} />
      ) : data.total ? (
        data.items.map((f) => (
          <Link
            className="signal"
            key={f.sensor}
            to={"/features?q=" + f.sensor}
          >
            <b>{f.sensor}</b>
            <span>
              <i
                style={{
                  width: (100 * f.score!) / (data.items[0].score || 1) + "%",
                }}
              />
            </span>
            {f.score?.toFixed(3)}
          </Link>
        ))
      ) : (
        <p>No eligible sensors.</p>
      )}
    </section>
  );
}

export function Overview() {
  const { data, ...state } = useData<Summary>("/yield/summary");
  const [metric, choose] = useState("yield");
  if (!data) return <State {...state} />;
  if (!data.daily.length)
    return (
      <section>
        No lots published. Run the pipeline to populate this view.
      </section>
    );
  const daily = data.daily.map((d) => ({
    ...d,
    date: day(d.day),
    yield: Math.round((10000 * d.passed) / d.total) / 100,
  }));
  const total = daily.reduce((a, b) => a + b.total, 0),
    passed = daily.reduce((a, b) => a + b.passed, 0);
  return (
    <>
      <div className="title">
        <div>
          <span className="eyebrow">SECOM / MANUFACTURING</span>
          <h1>Yield overview</h1>
        </div>
        <span className="date">
          <CalendarDays />
          {daily[0].date} – {daily.at(-1)?.date} {daily[0].day.slice(0, 4)}
        </span>
      </div>
      <div className="metrics">
        {[
          {
            name: "Overall yield",
            value: ((100 * passed) / total).toFixed(2) + "%",
            icon: Percent,
            color: "blue",
          },
          {
            name: "Lots tested",
            value: number(total),
            icon: Boxes,
            color: "slate",
          },
          {
            name: "Passed lots",
            value: number(passed),
            icon: CircleCheck,
            color: "green",
          },
          {
            name: "Failed lots",
            value: number(total - passed),
            icon: CircleAlert,
            color: "red",
          },
        ].map((m) => (
          <section key={m.name}>
            <span className={"tile " + m.color}>
              <m.icon />
            </span>
            <div>
              <small>{m.name}</small>
              <strong>{m.value}</strong>
            </div>
          </section>
        ))}
      </div>
      <div className="grid">
        <section>
          <div className="row">
            <h2>Lot trends</h2>
            <select
              aria-label="Trend metric"
              value={metric}
              onChange={(e) => choose(e.target.value)}
            >
              <option value="yield">Yield (%)</option>
              <option value="total">Lots tested</option>
            </select>
          </div>
          <div className="chart">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart
                data={daily}
                margin={{ left: -18, top: 12, right: 20 }}
              >
                <defs>
                  <linearGradient id="fill" x1="0" x2="0" y1="0" y2="1">
                    <stop offset="0" stopColor="#3274ed" stopOpacity=".24" />
                    <stop offset="1" stopColor="#3274ed" stopOpacity=".02" />
                  </linearGradient>
                </defs>
                <CartesianGrid
                  vertical={false}
                  stroke="#e6ebf1"
                  strokeDasharray="4 4"
                />
                <XAxis
                  dataKey="date"
                  tickLine={false}
                  axisLine={false}
                  minTickGap={25}
                  dy={8}
                />
                <YAxis
                  domain={metric === "yield" ? ["auto", 100] : [0, "auto"]}
                  tickLine={false}
                  axisLine={false}
                  unit={metric === "yield" ? "%" : ""}
                />
                <Tooltip />
                <Area
                  isAnimationActive={false}
                  dataKey={metric}
                  name={metric === "yield" ? "Yield" : "Lots tested"}
                  unit={metric === "yield" ? "%" : ""}
                  stroke="#2867de"
                  strokeWidth={2.25}
                  fill="url(#fill)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </section>
        <TopSignals />
      </div>
      <section>
        <div className="row">
          <h2>Data quality</h2>
          <Link to="/features?group=excluded">
            Review exclusions <ArrowUpRight />
          </Link>
        </div>
        <p>
          {data.sensors} sensors profiled · {data.ranked} ranked ·{" "}
          {data.constants} constant · {data.incomplete} over 50% missing
        </p>
        {data.checks.map((c) => (
          <div className="check" key={c.name}>
            <b>{c.name}</b>
            <span>{c.detail}</span>
            <span className={"tag " + (c.ok ? "Closed" : "Pending")}>
              {c.ok ? "Passed" : "Flagged"}
            </span>
          </div>
        ))}
      </section>
    </>
  );
}

export function Explorer({ manager }: { manager: boolean }) {
  const [params, setParams] = useSearchParams(),
    navigate = useNavigate();
  const [selected, select] = useState<Feature>(),
    [error, fail] = useState(""),
    [busy, wait] = useState(false);
  const page = Number(params.get("page") || 1);
  const { data, ...state } = useData<Page<Feature>>(
    "/features/ranking?" + params,
  );
  function filter(key: string, value: string) {
    const next = new URLSearchParams(params);
    next.set(key, value);
    if (key !== "page") next.delete("page");
    setParams(next, { replace: true });
  }
  return (
    <>
      <div className="title">
        <div>
          <span className="eyebrow">SECOM / SENSORS</span>
          <h1>Feature rankings</h1>
        </div>
      </div>
      <section>
        <div className="filters">
          <label className="search">
            <Search />
            <input
              aria-label="Search sensors"
              placeholder="Search sensor ID"
              value={params.get("q") || ""}
              onChange={(e) => filter("q", e.target.value)}
            />
          </label>
          <select
            aria-label="Sensor status"
            value={params.get("group") || "all"}
            onChange={(e) => filter("group", e.target.value)}
          >
            <option value="all">All sensors</option>
            <option value="ranked">Ranked</option>
            <option value="excluded">Excluded</option>
            <option value="constant">Constant</option>
            <option value="missing">High missingness</option>
          </select>
          <label className="inline">
            <input
              type="checkbox"
              checked={params.get("outliers") === "true"}
              onChange={(e) => filter("outliers", String(e.target.checked))}
            />
            Has outliers
          </label>
        </div>
        <p>
          Higher scores indicate greater separation between passing and failing
          lots. A score alone cannot establish the cause.
        </p>
        {!data ? (
          <State {...state} />
        ) : (
          <>
            <div className="table">
              <table>
                <thead>
                  <tr>
                    {[
                      "Rank",
                      "Sensor",
                      "Score",
                      "Missing",
                      "Outliers",
                      "Status",
                      "",
                    ].map((h) => (
                      <th key={h}>{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {data.items.map((f) => (
                    <tr key={f.sensor}>
                      <td>{f.rank ?? "—"}</td>
                      <td>
                        <b>{f.sensor}</b>
                      </td>
                      <td>{f.score?.toFixed(4) ?? "—"}</td>
                      <td>{f.missing_pct.toFixed(2)}%</td>
                      <td>{f.outliers}</td>
                      <td>{f.excluded || "Ranked"}</td>
                      <td>
                        {!!f.rank && (
                          <button
                            onClick={() => {
                              select(f);
                              fail("");
                            }}
                          >
                            {manager ? "Details" : "Investigate"}{" "}
                            <ArrowUpRight />
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <Pager
              total={data.total}
              page={page}
              set={(v) => filter("page", String(v))}
            />
          </>
        )}
      </section>
      {selected && (
        <dialog
          ref={(el) => {
            if (el && !el.open) el.showModal();
          }}
          onCancel={() => select(undefined)}
        >
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              wait(true);
              fail("");
              try {
                const c = await api<Investigation>("/investigations", {
                  sensor: selected.sensor,
                  title: new FormData(e.currentTarget).get("title"),
                });
                navigate("/workspace/" + c.id);
              } catch (err) {
                fail((err as Error).message);
                wait(false);
              }
            }}
          >
            <h2>
              {selected.sensor} · Rank {selected.rank}
            </h2>
            <p>
              Pass mean {selected.pass_mean?.toPrecision(5)} ({selected.pass_n}{" "}
              readings) · Fail mean {selected.fail_mean?.toPrecision(5)} (
              {selected.fail_n} readings)
            </p>
            {!manager && (
              <label>
                Investigation title
                <input
                  required
                  maxLength={500}
                  name="title"
                  defaultValue={"Review " + selected.sensor + " in failed lots"}
                />
              </label>
            )}
            {error && <p role="alert">{error}</p>}
            <div className="actions">
              <button type="button" onClick={() => select(undefined)}>
                Close
              </button>
              {!manager && (
                <button disabled={busy} className="primary">
                  Open investigation
                </button>
              )}
            </div>
          </form>
        </dialog>
      )}
    </>
  );
}
