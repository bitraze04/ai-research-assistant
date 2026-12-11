import { RotateCw } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { toolLabel } from "@/features/chat/tools";
import { errorMessage } from "@/lib/api/errors";
import { formatCompact, formatInteger, formatUsd } from "@/lib/format";

import { useUsage } from "../api";

function StatTile({
  label,
  value,
  exact,
  note,
}: {
  label: string;
  value: string;
  exact?: string;
  note?: string;
}) {
  return (
    <div className="rounded-lg border border-border bg-surface-raised px-4 py-3">
      <dt className="text-sm text-muted-foreground">{label}</dt>
      <dd className="mt-1 text-2xl font-semibold tracking-tight tabular-nums" title={exact}>
        {value}
        {exact && exact !== value && <span className="sr-only"> ({exact})</span>}
      </dd>
      {note && <dd className="mt-0.5 text-xs text-subtle-foreground">{note}</dd>}
    </div>
  );
}

const th = "px-3 py-2 text-left font-medium";
const thNum = "px-3 py-2 text-right font-medium";
const td = "px-3 py-2";
const tdNum = "px-3 py-2 text-right tabular-nums text-muted-foreground";

export function UsageSection() {
  const query = useUsage();

  if (query.isPending) {
    return (
      <div role="status" aria-label="Loading usage" className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        {[0, 1, 2, 3].map((i) => (
          <Skeleton key={i} className="h-[76px] rounded-lg" />
        ))}
      </div>
    );
  }

  if (query.isError) {
    return (
      <div className="rounded-lg border border-border px-4 py-6 text-center">
        <p className="text-base text-muted-foreground">{errorMessage(query.error)}</p>
        <Button className="mt-3" variant="secondary" size="sm" onClick={() => void query.refetch()}>
          Try again
        </Button>
      </div>
    );
  }

  const usage = query.data;
  const totalTokens = usage.input_tokens + usage.output_tokens;
  const cost = Number(usage.estimated_cost_usd);

  if (usage.requests === 0) {
    return (
      <p className="rounded-lg border border-dashed border-border-strong px-4 py-8 text-center text-base text-muted-foreground">
        No usage yet. Statistics appear after your first chat message.
      </p>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex justify-end">
        <Button variant="ghost" size="sm" onClick={() => void query.refetch()} loading={query.isRefetching}>
          {!query.isRefetching && <RotateCw />}
          Refresh
        </Button>
      </div>
      <dl className="-mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
        <StatTile
          label="Requests"
          value={formatCompact(usage.requests)}
          exact={formatInteger(usage.requests)}
          note={usage.failed_requests > 0 ? `${formatInteger(usage.failed_requests)} failed` : undefined}
        />
        <StatTile
          label="Input tokens"
          value={formatCompact(usage.input_tokens)}
          exact={formatInteger(usage.input_tokens)}
        />
        <StatTile
          label="Output tokens"
          value={formatCompact(usage.output_tokens)}
          exact={formatInteger(usage.output_tokens)}
        />
        <StatTile
          label="Estimated cost"
          value={formatUsd(usage.estimated_cost_usd)}
          note={cost === 0 && totalTokens > 0 ? "No prices set on the server" : undefined}
        />
      </dl>
      {cost === 0 && totalTokens > 0 && (
        <p className="-mt-3 text-xs text-subtle-foreground">
          Cost is estimated from per-token prices configured on the server (LLM_INPUT_COST_PER_MTOK and
          LLM_OUTPUT_COST_PER_MTOK). They're 0 by default, which suits free tiers.
        </p>
      )}

      {usage.by_model.length > 0 && (
        <div className="overflow-x-auto rounded-lg border border-border">
          <table className="w-full text-base">
            <caption className="border-b border-border bg-surface px-3 py-2 text-left text-sm font-medium">
              By model
            </caption>
            <thead className="text-sm text-muted-foreground">
              <tr>
                <th scope="col" className={th}>
                  Model
                </th>
                <th scope="col" className={thNum}>
                  Requests
                </th>
                <th scope="col" className={thNum}>
                  Failed
                </th>
                <th scope="col" className={thNum}>
                  Tokens in / out
                </th>
                <th scope="col" className={thNum}>
                  Avg. latency
                </th>
                <th scope="col" className={thNum}>
                  Cost
                </th>
              </tr>
            </thead>
            <tbody>
              {usage.by_model.map((row) => (
                <tr key={row.model} className="border-t border-border">
                  <td className={`${td} font-mono text-sm break-all`}>{row.model}</td>
                  <td className={tdNum}>{formatInteger(row.requests)}</td>
                  <td className={tdNum}>{formatInteger(row.failed_requests)}</td>
                  <td className={`${tdNum} whitespace-nowrap`}>
                    {formatCompact(row.input_tokens)} / {formatCompact(row.output_tokens)}
                  </td>
                  <td className={`${tdNum} whitespace-nowrap`}>{(row.avg_latency_ms / 1000).toFixed(1)} s</td>
                  <td className={tdNum}>{formatUsd(row.estimated_cost_usd)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {usage.tools.length > 0 && (
        <div className="overflow-x-auto rounded-lg border border-border">
          <table className="w-full text-base">
            <caption className="border-b border-border bg-surface px-3 py-2 text-left text-sm font-medium">
              Tools used by the assistant
            </caption>
            <thead className="text-sm text-muted-foreground">
              <tr>
                <th scope="col" className={th}>
                  Tool
                </th>
                <th scope="col" className={thNum}>
                  Calls
                </th>
                <th scope="col" className={thNum}>
                  Failed
                </th>
                <th scope="col" className={thNum}>
                  Avg. time
                </th>
              </tr>
            </thead>
            <tbody>
              {usage.tools.map((row) => (
                <tr key={row.tool} className="border-t border-border">
                  <td className={td}>{toolLabel({ name: row.tool })}</td>
                  <td className={tdNum}>{formatInteger(row.calls)}</td>
                  <td className={tdNum}>{formatInteger(row.failed_calls)}</td>
                  <td className={`${tdNum} whitespace-nowrap`}>{formatInteger(row.avg_latency_ms)} ms</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
