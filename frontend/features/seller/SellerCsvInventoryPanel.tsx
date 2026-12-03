"use client";

import React, { useState } from "react";
import { Button } from "@/components/ui/Button";
import { extractApiError } from "@/features/auth/authService";
import {
  SellerCsvPreview,
  SellerInventoryUnit,
  SellerListing,
  sellerService,
} from "./sellerService";

interface SellerCsvInventoryPanelProps {
  listing: SellerListing;
  units: SellerInventoryUnit[];
  loadingUnits: boolean;
  onInventoryChanged: (updatedListing?: SellerListing) => Promise<void>;
}

const INVENTORY_BADGE_STYLES: Record<string, string> = {
  AVAILABLE: "bg-[#f6ffed] border-[#b7eb8f] text-[#237804]",
  RESERVED: "bg-[#fff7ed] border-[#fed7aa] text-[#c26300]",
  SOLD: "bg-[#f0f9ff] border-[#bae6fd] text-[#0369a1]",
  EXPIRED: "bg-[#fff1f0] border-[#ffccc7] text-[#cf1322]",
};

export function SellerCsvInventoryPanel({
  listing,
  units,
  loadingUnits,
  onInventoryChanged,
}: SellerCsvInventoryPanelProps) {
  const [csvFile, setCsvFile] = useState<File | null>(null);
  const [csvText, setCsvText] = useState("");
  const [preview, setPreview] = useState<SellerCsvPreview | null>(null);
  const [previewing, setPreviewing] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [converting, setConverting] = useState(false);
  const [convertOnConfirm, setConvertOnConfirm] = useState(false);
  const [transferableChecked, setTransferableChecked] = useState(
    Boolean(listing.is_transferable_declared)
  );
  const [convertInstructions, setConvertInstructions] = useState(
    listing.redemption_instructions || ""
  );
  const [statusFeedback, setStatusFeedback] = useState<{
    type: "success" | "error";
    text: string;
  } | null>(null);

  const handleDownloadTemplate = async () => {
    setStatusFeedback(null);
    try {
      const blob = await sellerService.downloadCsvTemplate();
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = "couponmart-inventory-template.csv";
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      URL.revokeObjectURL(url);
    } catch (err: unknown) {
      const parsed = extractApiError(err, "Unable to download CSV template.");
      setStatusFeedback({ type: "error", text: parsed.message });
    }
  };

  const handlePreview = async () => {
    if (previewing) return;
    setStatusFeedback(null);
    if (!csvFile && !csvText.trim()) {
      setStatusFeedback({
        type: "error",
        text: "Select a CSV file or paste CSV rows before validating.",
      });
      return;
    }
    setPreviewing(true);
    try {
      const res = await sellerService.previewCsvInventory(listing.id, {
        file: csvFile,
        csvContent: csvText,
      });
      setPreview(res);
      if (!res.confirm_eligible) {
        setStatusFeedback({
          type: "error",
          text: `${res.invalid_count} invalid row(s) detected. Resolve issues before confirming.`,
        });
      }
    } catch (err: unknown) {
      const parsed = extractApiError(err, "CSV preview validation failed.");
      setPreview(null);
      setStatusFeedback({ type: "error", text: parsed.message });
    } finally {
      setPreviewing(false);
    }
  };

  const handleConfirmUpload = async () => {
    if (confirming || !preview || !preview.confirm_eligible) return;
    setStatusFeedback(null);
    if (listing.is_sample_showcase && convertOnConfirm && !transferableChecked) {
      setStatusFeedback({
        type: "error",
        text: "Confirm coupon ownership and transferability before publishing as purchasable.",
      });
      return;
    }
    setConfirming(true);
    try {
      const res = await sellerService.confirmCsvInventory(listing.id, {
        file: csvFile,
        csvContent: csvText,
        convertAndPublish: listing.is_sample_showcase && convertOnConfirm,
        isTransferableDeclared: transferableChecked,
      });
      setPreview(null);
      setCsvFile(null);
      setCsvText("");
      setConvertOnConfirm(false);
      setStatusFeedback({
        type: "success",
        text: res.converted_to_purchasable
          ? `Encrypted ${res.imported_count} coupon unit(s) and promoted listing to ${res.listing.listing_status}.`
          : `Encrypted and added ${res.imported_count} coupon unit(s) to inventory.`,
      });
      await onInventoryChanged(res.listing);
    } catch (err: unknown) {
      const parsed = extractApiError(err, "Unable to commit CSV inventory upload.");
      setStatusFeedback({ type: "error", text: parsed.message });
    } finally {
      setConfirming(false);
    }
  };

  const handleConvertShowcase = async () => {
    if (converting) return;
    setStatusFeedback(null);
    if (!transferableChecked) {
      setStatusFeedback({
        type: "error",
        text: "Check the transferability declaration before publishing.",
      });
      return;
    }
    setConverting(true);
    try {
      const updated = await sellerService.convertToPurchasable(listing.id, {
        is_transferable_declared: true,
        redemption_instructions: convertInstructions.trim() || undefined,
        publish_immediately: true,
      });
      setStatusFeedback({
        type: "success",
        text: `Listing "${updated.title}" converted to verified purchasable stock (${updated.listing_status}).`,
      });
      await onInventoryChanged(updated);
    } catch (err: unknown) {
      const parsed = extractApiError(err, "Unable to convert showcase offer.");
      setStatusFeedback({ type: "error", text: parsed.message });
    } finally {
      setConverting(false);
    }
  };

  return (
    <div className="space-y-5">
      {/* Live Per-Listing Counters */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        {(listing.is_sample_showcase
          ? [
              { label: "Internal Available", val: listing.internal_available_quantity || 0 },
              { label: "Internal Reserved", val: listing.internal_reserved_quantity || 0 },
              { label: "Internal Sold", val: listing.internal_sold_quantity || 0 },
              { label: "Merchant CSV Ready", val: listing.available_quantity },
            ]
          : [
              { label: "Available", val: listing.available_quantity },
              { label: "Reserved", val: listing.reserved_quantity },
              { label: "Sold", val: listing.sold_quantity },
              { label: "Expired", val: listing.expired_quantity || 0 },
            ]
        ).map((stat) => (
          <div
            key={stat.label}
            className="rounded-2xl border border-[#f1e5d8] bg-[#fffcf8] px-3.5 py-2.5"
          >
            <p className="text-[10.5px] font-bold uppercase text-[#88796f]">{stat.label}</p>
            <p className="text-lg font-extrabold text-[#32190f]">{stat.val}</p>
          </div>
        ))}
      </div>

      {/* CSV Upload Section */}
      <div className="rounded-2xl border border-[#f1e5d8] bg-[#fffcf8] p-4 sm:p-5 space-y-3.5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="text-sm font-extrabold text-[#32190f]">
              Bulk Inventory Upload (CSV)
            </h3>
            <p className="text-xs text-[#7c6c62]">
              Required header: <code className="font-mono font-bold">coupon_code</code>, optional:{" "}
              <code className="font-mono font-bold">expires_at</code> (YYYY-MM-DD). Example rows
              like EXAMPLE-DO-NOT-USE-0000 are automatically rejected.
            </p>
          </div>
          <Button type="button" variant="outline" size="sm" onClick={handleDownloadTemplate}>
            Download CSV Template
          </Button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
          <div>
            <label htmlFor="csv-file-input" className="block font-bold mb-1 text-[#32190f]">
              Choose CSV File (max 500 rows, 1 MB)
            </label>
            <input
              id="csv-file-input"
              type="file"
              accept=".csv,text/csv"
              onChange={(e) => {
                const picked = e.target.files?.[0] || null;
                setCsvFile(picked);
                setPreview(null);
              }}
              className="w-full rounded-xl border border-[#f1e5d8] bg-white px-3 py-2 text-xs file:mr-3 file:rounded-full file:border-0 file:bg-[#fff7ed] file:px-3 file:py-1 file:text-xs file:font-bold file:text-[#e77a00]"
            />
            {csvFile && (
              <p className="mt-1 text-[11px] font-semibold text-[#32190f]">
                Selected: {csvFile.name}
              </p>
            )}
          </div>

          <div>
            <label htmlFor="csv-paste-input" className="block font-bold mb-1 text-[#32190f]">
              Or Paste CSV Rows
            </label>
            <textarea
              id="csv-paste-input"
              rows={3}
              value={csvText}
              onChange={(e) => {
                setCsvText(e.target.value);
                if (csvFile) setCsvFile(null);
                setPreview(null);
              }}
              placeholder={"coupon_code,expires_at\nREAL-VOUCHER-1001,2027-06-30"}
              className="w-full rounded-xl border border-[#f1e5d8] bg-white px-3 py-2 font-mono text-xs"
            />
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <Button
            type="button"
            variant="secondary"
            size="sm"
            disabled={previewing}
            onClick={handlePreview}
          >
            {previewing ? "Validating CSV..." : "Preview & Validate CSV"}
          </Button>
        </div>

        {preview && (
          <div className="space-y-3 pt-2 border-t border-[#f1e5d8]">
            <div className="flex flex-wrap items-center gap-2 text-xs">
              <span className="px-2.5 py-0.5 rounded-full bg-white border border-[#f1e5d8] font-bold">
                Rows: {preview.total_rows}
              </span>
              <span className="px-2.5 py-0.5 rounded-full bg-[#f6ffed] border border-[#b7eb8f] text-[#237804] font-bold">
                Valid: {preview.valid_count}
              </span>
              {preview.invalid_count > 0 && (
                <span className="px-2.5 py-0.5 rounded-full bg-[#fff1f0] border border-[#ffccc7] text-[#cf1322] font-bold">
                  Invalid: {preview.invalid_count}
                </span>
              )}
              {preview.duplicate_count > 0 && (
                <span className="px-2.5 py-0.5 rounded-full bg-[#fff7ed] border border-[#fed7aa] text-[#b45309] font-bold">
                  Duplicates: {preview.duplicate_count}
                </span>
              )}
              {preview.expired_count > 0 && (
                <span className="px-2.5 py-0.5 rounded-full bg-[#fff1f0] border border-[#ffccc7] text-[#cf1322] font-bold">
                  Expired: {preview.expired_count}
                </span>
              )}
            </div>

            <div
              tabIndex={0}
              role="region"
              aria-labelledby="csv-preview-caption"
              className="overflow-x-auto rounded-2xl border border-[#f1e5d8] bg-white focus:outline-2 focus:outline-[#e77a00]"
            >
              <table className="w-full text-left text-xs border-collapse">
                <caption id="csv-preview-caption" className="sr-only">
                  CSV inventory validation preview rows
                </caption>
                <thead className="bg-[#fffcf8] border-b border-[#f1e5d8] text-[11px] uppercase text-[#7c6c62]">
                  <tr>
                    <th scope="col" className="px-3 py-2 font-bold">
                      Row
                    </th>
                    <th scope="col" className="px-3 py-2 font-bold">
                      Code Hint
                    </th>
                    <th scope="col" className="px-3 py-2 font-bold">
                      Expiry
                    </th>
                    <th scope="col" className="px-3 py-2 font-bold">
                      Status
                    </th>
                    <th scope="col" className="px-3 py-2 font-bold">
                      Validation Result
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#f8efe5]">
                  {preview.rows.map((row) => (
                    <tr
                      key={row.row_number}
                      className={row.status === "INVALID" ? "bg-[#fff1f0]/60" : ""}
                    >
                      <td className="px-3 py-2 font-semibold">{row.row_number}</td>
                      <td className="px-3 py-2 font-mono">{row.code_hint}</td>
                      <td className="px-3 py-2 text-[#7c6c62]">
                        {row.expires_at
                          ? new Date(row.expires_at).toLocaleDateString("en-IN")
                          : "Listing Default"}
                      </td>
                      <td className="px-3 py-2">
                        <span
                          className={`px-2 py-0.5 rounded-full border text-[10.5px] font-bold ${
                            row.status === "VALID"
                              ? "bg-[#f6ffed] border-[#b7eb8f] text-[#237804]"
                              : "bg-[#fff1f0] border-[#ffccc7] text-[#cf1322]"
                          }`}
                        >
                          {row.status}
                        </span>
                      </td>
                      <td className="px-3 py-2 text-[#594b42]">
                        {row.error_message || "Ready to encrypt & store"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {listing.is_sample_showcase && preview.confirm_eligible && (
              <div className="space-y-2 rounded-xl bg-white border border-[#f1e5d8] p-3 text-xs">
                <label className="flex items-start gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={convertOnConfirm}
                    onChange={(e) => setConvertOnConfirm(e.target.checked)}
                    className="mt-0.5 rounded border-[#d9c7b6] text-[#e77a00]"
                  />
                  <span>
                    Convert this promotional entitlement offer to merchant code vault inventory
                    immediately upon confirming.
                  </span>
                </label>
                {convertOnConfirm && (
                  <label className="flex items-start gap-2 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={transferableChecked}
                      onChange={(e) => setTransferableChecked(e.target.checked)}
                      className="mt-0.5 rounded border-[#d9c7b6] text-[#e77a00]"
                    />
                    <span>
                      I declare uploaded codes are unused, transferable, and valid through their
                      expiry date.
                    </span>
                  </label>
                )}
              </div>
            )}

            <Button
              type="button"
              variant="primary"
              size="sm"
              disabled={!preview.confirm_eligible || confirming}
              onClick={handleConfirmUpload}
            >
              {confirming
                ? "Encrypting & Saving Codes..."
                : `Confirm & Encrypt ${preview.valid_count} Code(s)`}
            </Button>
          </div>
        )}
      </div>

      {/* Explicit Entitlement-to-Merchant-Vault Conversion Section */}
      {listing.is_sample_showcase && (
        <div className="rounded-2xl border border-[#fed7aa] bg-[#fff7ed] p-4 sm:p-5 space-y-3 text-xs">
          <div>
            <h3 className="text-sm font-extrabold text-[#b45309]">
              Convert Promotional Entitlement to Merchant Code Vault
            </h3>
            <p className="text-[#7c6c62] mt-0.5">
              Requires at least one valid, non-expired encrypted code unit uploaded above and your
              transferability declaration.
            </p>
          </div>

          <div>
            <label htmlFor="conv-instructions" className="block font-bold mb-1 text-[#32190f]">
              Redemption Instructions for Buyers (Optional)
            </label>
            <textarea
              id="conv-instructions"
              rows={2}
              value={convertInstructions}
              onChange={(e) => setConvertInstructions(e.target.value)}
              placeholder="Only revealed after Razorpay payment capture..."
              className="w-full rounded-xl border border-[#f1e5d8] bg-white px-3 py-2 text-xs"
            />
          </div>

          <label className="flex items-start gap-2 cursor-pointer text-[#32190f]">
            <input
              type="checkbox"
              checked={transferableChecked}
              onChange={(e) => setTransferableChecked(e.target.checked)}
              className="mt-0.5 rounded border-[#d9c7b6] text-[#e77a00]"
            />
            <span>
              I confirm ownership of uploaded coupon units and declare they are transferable to
              verified buyers.
            </span>
          </label>

          <Button
            type="button"
            variant="primary"
            size="sm"
            disabled={!listing.eligible_for_conversion || converting}
            onClick={handleConvertShowcase}
          >
            {converting
              ? "Converting..."
              : listing.eligible_for_conversion
              ? "Convert & Publish Listing"
              : "Upload Valid CSV Stock First"}
          </Button>
        </div>
      )}

      {statusFeedback && (
        <p
          role="status"
          className={`text-xs font-semibold ${
            statusFeedback.type === "success" ? "text-[#237804]" : "text-red-600"
          }`}
        >
          {statusFeedback.text}
        </p>
      )}

      {/* Vault Units List */}
      <div className="space-y-2">
        <h3 className="text-xs font-extrabold uppercase tracking-wider text-[#7c6c62]">
          Stored Encrypted Units ({units.length})
        </h3>
        {loadingUnits ? (
          <p className="text-xs text-[#7c6c62]">Loading inventory units...</p>
        ) : units.length === 0 ? (
          <p className="text-xs text-[#7c6c62] py-3">
            No encrypted units stored for this listing yet. Upload codes using the CSV tool above.
          </p>
        ) : (
          units.map((unit) => {
            const eff = unit.effective_status || unit.inventory_status;
            const pillClass =
              INVENTORY_BADGE_STYLES[eff] || "bg-white border-[#f1e5d8] text-[#32190f]";
            return (
              <div
                key={unit.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[#f1e5d8] bg-[#fffcf8] px-4 py-2.5 text-xs"
              >
                <div className="flex flex-wrap items-center gap-2.5">
                  <span className="font-mono font-bold text-[#32190f]">{unit.code_hint}</span>
                  <span
                    className={`px-2 py-0.5 rounded-full border text-[10px] font-bold ${
                      unit.inventory_mode === "INTERNAL_ENTITLEMENT"
                        ? "bg-[#fff7ed] border-[#fed7aa] text-[#b45309]"
                        : "bg-[#f6ffed] border-[#b7eb8f] text-[#237804]"
                    }`}
                  >
                    {unit.inventory_mode === "INTERNAL_ENTITLEMENT"
                      ? "INTERNAL ENTITLEMENT"
                      : "MERCHANT REAL"}
                  </span>
                  {unit.expires_at && (
                    <span className="text-[11px] text-[#7c6c62]">
                      Expires {new Date(unit.expires_at).toLocaleDateString("en-IN")}
                    </span>
                  )}
                </div>
                <span className={`px-2.5 py-0.5 rounded-full border text-[11px] font-bold ${pillClass}`}>
                  {eff}
                </span>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
