import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";
import { EVIDENCE_STATUS_BADGE, EVIDENCE_STATUS_LABEL } from "@/lib/format";
import type { EvidenceStatus } from "@/lib/types";

export function EvidenceBadge({ status, className }: { status: EvidenceStatus; className?: string }) {
  return (
    <span className={cn("inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium", EVIDENCE_STATUS_BADGE[status], className)}>
      {EVIDENCE_STATUS_LABEL[status]}
    </span>
  );
}

export { Badge };
