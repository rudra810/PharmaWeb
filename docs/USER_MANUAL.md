# PharmaWeb User & Onboarding Manual

## Part 1: Onboarding a New Pharmacy

1. Open PharmaWeb and click **Get Started** (`/register`).
2. Select your package:
   - **PharmaWeb Subscription (₹499/month):** Managed public site + full owner dashboard + inventory + GST billing + up to 3 staff accounts.
   - **One-Time Website (₹3,000 one-time):** Static website source ZIP + QR code + self-host guide.
3. Fill in pharmacy name, owner name, email, phone, city, state, and password.
4. You will land in your dedicated dashboard at `/dashboard`.

## Part 2: Setting Up Disclosures (My Pharmacy)

1. Navigate to **My Pharmacy**.
2. Complete **Licensed Premises Details** (address, pincode, GSTIN, public phone, email, hours, Google Maps URL) and click **Save Pharmacy Profile**.
3. Under **Drug Licences**, click **Add Licence**. Enter the licence type, number, holder name, authority, and validity. Upload a PDF/image proof — documents are stored **privately** for admin verification only.
4. Under **Registered Pharmacists**, add the pharmacist name, State Pharmacy Council registration number, qualification, and optionally upload a display photograph.
5. Check the **Disclosure Readiness Checklist** panel at the top for any missing items or pending verifications.

## Part 3: Managing Inventory & Batches

1. Add master products in **Medicine Catalogue** (brand, generic, composition, strength, dosage form, HSN code, GST rate, barcode, category).
2. Add batch stock in **Batch Management** (batch number, expiry date, purchase price, selling price, MRP, quantity, minimum stock alert).
3. Use **Import CSV / XLSX** on the **Inventory** page for bulk stock uploads. Required header: `brand_name`. Optional batch headers: `batch_number`, `expiry_date` (`YYYY-MM-DD`), `purchase_price`, `selling_price`, `mrp`, `available_qty`, `min_stock_threshold`.
4. **Safety rules enforced automatically:**
   - Expired batches cannot be billed in POS.
   - FEFO (First-Expiry-First-Out) automatically selects the earliest valid expiring batch first.
   - Stock cannot go negative.

## Part 4: GST Billing / POS & Returns

1. Open **Billing / POS**.
2. Search medicines by name or scan a barcode and press **Add**.
3. Choose **Intra-State (CGST + SGST)** or **Inter-State (IGST)**, and **GST Inclusive** or **GST Exclusive** pricing.
4. Leave batch on **FEFO Auto** or pick a specific valid batch.
5. Click **Generate GST Invoice**. The sale saves atomically and deducts batch stock immediately (protected against accidental duplicate submissions).
6. Print a thermal receipt, download the PDF invoice, or click **Share on WhatsApp**.
7. To process returns or cancel an invoice, open **Sales**, locate the invoice, and choose **Sales Return** or **Cancel Invoice** (restores stock with full audit trail).

## Part 5: Public Website, QR Code & Static Export

1. Open **Website Management**.
2. Choose one of the three themes: **Emerald Clinical**, **Modern Forest**, or **Clean Minimal**.
3. Customize slug (`/p/your-name`), tagline, about text, SEO metadata, and visibility toggles.
4. Click **Publish Stock Update** regularly to refresh the public **Last Updated** timestamp.
5. Download your printable counter **QR Code** (`PNG`).
6. For the **₹3,000 One-Time Website Package**, click **Export ZIP** to download complete static HTML/CSS/JS source files, QR codes, JSON data backup, and `HOSTING_AND_MAINTENANCE.md`.

## Part 6: Staff, Subscription & Payments

- **Staff Management:** Create up to 3 staff accounts (Pharmacist or Pharmacy Staff) on the base subscription.
- **Subscription:** View manual UPI instructions, copy the UPI ID, transfer funds, and submit your 12-digit UTR reference. A PharmaWeb super-admin verifies the payment and activates/extends your plan.
- **Support:** Submit support tickets directly from the Subscription page.
