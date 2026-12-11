import React from 'react';
import { Printer, X, CheckCircle, Pill } from 'lucide-react';

const ReceiptModal = ({ isOpen, onClose, saleData }) => {
  if (!isOpen || !saleData) return null;

  const handlePrint = () => {
    window.print();
  };

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto bg-slate-900/60 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl shadow-2xl max-w-md w-full overflow-hidden border border-slate-200 animate-in fade-in zoom-in-95 duration-200">
        {/* Header Actions */}
        <div className="p-4 bg-slate-50 border-b border-slate-100 flex items-center justify-between no-print">
          <div className="flex items-center gap-2 text-teal-600">
            <CheckCircle className="w-5 h-5 text-emerald-500" />
            <span className="font-semibold text-slate-800 text-sm">Sale Completed Successfully</span>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={handlePrint}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold text-teal-700 bg-teal-50 hover:bg-teal-100 rounded-lg transition"
            >
              <Printer className="w-4 h-4" />
              Print Receipt
            </button>
            <button
              onClick={onClose}
              className="p-1.5 text-slate-400 hover:text-slate-600 rounded-lg hover:bg-slate-100 transition"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* Printable Receipt Body */}
        <div id="printable-receipt" className="p-6 text-slate-800 text-sm space-y-4">
          {/* Pharmacy Branding */}
          <div className="text-center border-b border-dashed border-slate-300 pb-4">
            <div className="inline-flex items-center justify-center w-10 h-10 rounded-full bg-teal-100 text-teal-700 mb-2">
              <Pill className="w-5 h-5" />
            </div>
            <h2 className="text-lg font-bold tracking-tight text-slate-900">PHARMACARE PHARMACY</h2>
            <p className="text-xs text-slate-500">Official Campus Dispensary & Healthcare</p>
            <p className="text-xs text-slate-500">Tel: +92 21 34567890 | NTN: 902144-1</p>
          </div>

          {/* Invoice Meta */}
          <div className="text-xs space-y-1 border-b border-dashed border-slate-200 pb-3">
            <div className="flex justify-between">
              <span className="text-slate-500">Invoice No:</span>
              <span className="font-mono font-bold text-slate-800">{saleData.invoice_number}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Date & Time:</span>
              <span>{new Date(saleData.sale_date).toLocaleString()}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Cashier:</span>
              <span>{saleData.cashier_name || 'System'}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Customer:</span>
              <span className="font-medium">{saleData.customer_name || 'Walk-in Customer'}</span>
            </div>
            {saleData.customer_phone && (
              <div className="flex justify-between">
                <span className="text-slate-500">Phone:</span>
                <span>{saleData.customer_phone}</span>
              </div>
            )}
          </div>

          {/* Line Items Table */}
          <div>
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b border-slate-300 text-slate-500 text-left">
                  <th className="py-1">Item (Batch)</th>
                  <th className="py-1 text-center">Qty</th>
                  <th className="py-1 text-right">Price</th>
                  <th className="py-1 text-right">Total</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {saleData.details && saleData.details.map((item, idx) => (
                  <tr key={idx} className="py-1.5">
                    <td className="py-1.5">
                      <div className="font-semibold text-slate-800">{item.medicine_name}</div>
                      <div className="text-[10px] text-slate-500 font-mono">B:{item.batch_number}</div>
                    </td>
                    <td className="py-1.5 text-center font-medium">{item.quantity}</td>
                    <td className="py-1.5 text-right font-mono">Rs.{parseFloat(item.unit_price).toFixed(2)}</td>
                    <td className="py-1.5 text-right font-mono font-bold">Rs.{parseFloat(item.subtotal).toFixed(2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Totals Summary */}
          <div className="border-t border-dashed border-slate-300 pt-3 space-y-1.5 text-xs">
            <div className="flex justify-between text-slate-600">
              <span>Subtotal:</span>
              <span className="font-mono">Rs.{parseFloat(saleData.subtotal).toFixed(2)}</span>
            </div>
            {parseFloat(saleData.discount_amount) > 0 && (
              <div className="flex justify-between text-emerald-600 font-medium">
                <span>Discount / Loyalty:</span>
                <span className="font-mono">-Rs.{parseFloat(saleData.discount_amount).toFixed(2)}</span>
              </div>
            )}
            {parseFloat(saleData.tax_amount) > 0 && (
              <div className="flex justify-between text-slate-600">
                <span>Tax:</span>
                <span className="font-mono">+Rs.{parseFloat(saleData.tax_amount).toFixed(2)}</span>
              </div>
            )}
            <div className="flex justify-between text-sm font-bold text-slate-900 border-t border-slate-200 pt-1.5">
              <span>Grand Total:</span>
              <span className="font-mono text-teal-700">Rs.{parseFloat(saleData.total_amount).toFixed(2)}</span>
            </div>
            <div className="flex justify-between text-slate-600 pt-1">
              <span>Paid ({saleData.payment_method}):</span>
              <span className="font-mono">Rs.{parseFloat(saleData.paid_amount).toFixed(2)}</span>
            </div>
            <div className="flex justify-between text-slate-600">
              <span>Change Returned:</span>
              <span className="font-mono">Rs.{parseFloat(saleData.change_amount).toFixed(2)}</span>
            </div>
          </div>

          {/* Footer Note */}
          <div className="text-center text-[11px] text-slate-500 border-t border-dashed border-slate-200 pt-3 space-y-1">
            <p className="font-medium">Thank you for choosing PharmaCare!</p>
            <p>Medicines once sold cannot be returned without original receipt within 7 days.</p>
            <p className="text-[10px] text-slate-400 font-mono">Powered by Microsoft SQL Server • DBMS Group 07</p>
          </div>
        </div>

        {/* Modal Bottom Buttons */}
        <div className="p-4 bg-slate-50 border-t border-slate-100 flex justify-end gap-2 no-print">
          <button
            onClick={onClose}
            className="px-4 py-2 text-xs font-semibold text-slate-700 bg-white border border-slate-200 rounded-lg hover:bg-slate-100 transition"
          >
            Done
          </button>
          <button
            onClick={handlePrint}
            className="inline-flex items-center gap-1.5 px-4 py-2 text-xs font-semibold text-white bg-teal-600 rounded-lg hover:bg-teal-700 transition shadow-sm"
          >
            <Printer className="w-4 h-4" />
            Print Receipt
          </button>
        </div>
      </div>
    </div>
  );
};

export default ReceiptModal;
