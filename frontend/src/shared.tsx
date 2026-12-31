import { ChevronLeft, ChevronRight } from "lucide-react";

export const number = (n: number) => n.toLocaleString("en-US");
export const day = (d: string) =>
  new Date(d + "T00:00").toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
  });
export function State({
  error,
  reload,
}: {
  error: string;
  reload: () => void;
}) {
  return error ? (
    <div className="notice" role="alert">
      {error} <button onClick={reload}>Retry</button>
    </div>
  ) : (
    <div className="loading" role="status">
      Loading…
    </div>
  );
}
export function Pager({
  page,
  set,
  total,
}: {
  page: number;
  set: (p: number) => void;
  total: number;
}) {
  return (
    <div className="pager">
      <span>
        {total
          ? (page - 1) * 12 +
            1 +
            "–" +
            Math.min(page * 12, total) +
            " of " +
            number(total)
          : "No matching records"}
      </span>
      <button
        aria-label="Previous page"
        disabled={page <= 1}
        onClick={() => set(page - 1)}
      >
        <ChevronLeft />
      </button>
      <button
        aria-label="Next page"
        disabled={page * 12 >= total}
        onClick={() => set(page + 1)}
      >
        <ChevronRight />
      </button>
    </div>
  );
}
export function Status({ value }: { value: string }) {
  return <span className={"tag " + value}>{value}</span>;
}
