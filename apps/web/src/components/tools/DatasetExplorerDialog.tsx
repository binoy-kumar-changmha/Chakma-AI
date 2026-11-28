"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Search } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { searchDataset } from "@/lib/api";
import type { DatasetRow } from "@/lib/types";

export function DatasetExplorerDialog({
  open,
  onOpenChange,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  const [query, setQuery] = useState("");
  const [rows, setRows] = useState<DatasetRow[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const loadedRef = useRef(false);

  const runSearch = useCallback(async (q: string) => {
    setLoading(true);
    try {
      const data = await searchDataset(q, 40, 0);
      setRows(data.rows || []);
      setTotal(data.total || 0);
    } catch {
      // ignore fetch errors
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!open || loadedRef.current) return;
    loadedRef.current = true;
    searchDataset("", 40, 0)
      .then((d) => {
        setRows(d.rows || []);
        setTotal(d.total || 0);
      })
      .catch(() => {});
  }, [open]);

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-4xl border-white/15 bg-[#1f1e1d] text-foreground">
        <DialogHeader>
          <DialogTitle>Dataset explorer</DialogTitle>
          <DialogDescription>
            Browse or search the processed amlan107 multi-script corpus ({total.toLocaleString()} matching rows).
          </DialogDescription>
        </DialogHeader>

        <div className="flex gap-2">
          <Input
            id="dsSearch"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter") void runSearch(query);
            }}
            placeholder="Search English, Bangla, Chakma, or Romanized..."
            className="border-white/10 bg-[#262624]"
          />
          <Button
            type="button"
            onClick={() => void runSearch(query)}
            disabled={loading}
          >
            <Search className="h-4 w-4" />
            <span>{loading ? "Searching..." : "Search"}</span>
          </Button>
        </div>

        <div className="max-h-[55dvh] overflow-y-auto rounded-xl border border-white/10 bg-[#262624]">
          <Table>
            <TableHeader className="sticky top-0 bg-[#1a1918]">
              <TableRow className="border-white/10 hover:bg-transparent">
                <TableHead className="text-xs uppercase text-muted-foreground">English</TableHead>
                <TableHead className="text-xs uppercase text-muted-foreground">Bangla</TableHead>
                <TableHead className="text-xs uppercase text-muted-foreground">Chakma</TableHead>
                <TableHead className="text-xs uppercase text-muted-foreground">Bangla-Chakma</TableHead>
                <TableHead className="text-xs uppercase text-muted-foreground">Romanized</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {rows.map((row, idx) => (
                <TableRow key={idx} className="border-white/5 hover:bg-white/[0.03]">
                  <TableCell className="whitespace-normal">{row.en}</TableCell>
                  <TableCell className="font-bangla whitespace-normal">{row.bn}</TableCell>
                  <TableCell className="font-chakma whitespace-normal">{row.ccp}</TableCell>
                  <TableCell className="font-bangla whitespace-normal">{row.ccp_bn}</TableCell>
                  <TableCell className="whitespace-normal text-muted-foreground">
                    {row.ccp_roman}
                  </TableCell>
                </TableRow>
              ))}
              {!loading && rows.length === 0 && (
                <TableRow>
                  <TableCell colSpan={5} className="py-8 text-center text-muted-foreground">
                    No matching rows found.
                  </TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </div>
      </DialogContent>
    </Dialog>
  );
}
