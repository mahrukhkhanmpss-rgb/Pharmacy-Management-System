import React, { useState, useEffect } from 'react';
import { RotateCcw, Plus, Search, AlertCircle, CheckCircle, X, Receipt } from 'lucide-react';
import api from '../api/axios';
import { useAuth } from '../context/AuthContext';

const Returns = () => {
  const { hasRole } = useAuth();
  const [returns, setReturns] = useState([]);
  const [sales, setSales] = useState([]);
  const [selectedSaleId, setSelectedSaleId] = useState('');
  const [selectedSale, setSelectedSale] = useState(null);
  const [returnItems, setReturnItems] = useState([]);
  const [reason, setReason] = useState('Doctor altered prescription; medication unconsumed');
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [message, setMessage] = useState({ type: '', text: '' });

  const fetchReturns = async () => {
    setLoading(true);
    try {
      const [rRes, sRes] = await Promise.all([
        api.get('/returns'),
        api.get('/sales')
      ]);
      setReturns(rRes.data);
      setSales(sRes.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchReturns();
  }, []);

  const handleSaleSelect = async (saleId) => {
    setSelectedSaleId(saleId);
    if (!saleId) {
      setSelectedSale(null);
      setReturnItems([]);
      return;
    }

    try {
      const res = await api.get(`/sales/${saleId}`);
      setSelectedSale(res.data);
      setReturnItems(
        res.data.details.map((d) => ({
          sale_detail_id: d.sale_detail_id,
          medicine_name: d.medicine_name,
          batch_id: d.batch_id,
          batch_number: d.batch_number,
          sold_quantity: d.quantity,
          return_quantity: 0,
          unit_price: parseFloat(d.unit_price),
        }))
      );
    } catch (err) {
      console.error(err);
    }
  };

  const handleQuantityChange = (idx, qty) => {
    const updated = [...returnItems];
    const maxQty = updated[idx].sold_quantity;
    updated[idx].return_quantity = Math.max(0, Math.min(maxQty, parseInt(qty) || 0));
    setReturnItems(updated);
  };

  const calculateTotalRefund = () => {
    return returnItems.reduce((sum, item) => sum + item.return_quantity * item.unit_price, 0);
  };

  const handleSubmitReturn = async (e) => {
    e.preventDefault();
    const itemsToRefund = returnItems.filter((i) => i.return_quantity > 0);
    if (itemsToRefund.length === 0) {
      setMessage({ type: 'error', text: 'Please select at least 1 unit of medicine to return.' });
      return;
    }

    try {
      const payload = {
        sale_id: parseInt(selectedSaleId),
        reason: reason,
        items: itemsToRefund.map((i) => ({
          sale_detail_id: i.sale_detail_id,
          batch_id: i.batch_id,
          quantity: i.return_quantity,
          refund_amount: i.return_quantity * i.unit_price,
        }))
      };

      await api.post('/returns', payload);
      setMessage({ type: 'success', text: 'Return processed! Batch stock restored and refund logged.' });
      setShowModal(false);
      setSelectedSaleId('');
      setSelectedSale(null);
      setReturnItems([]);
      fetchReturns();
    } catch (err) {
      setMessage({ type: 'error', text: err.response?.data?.detail || 'Return processing failed' });
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-white p-6 rounded-2xl border border-slate-200 shadow-sm">
        <div>
          <h1 className="text-xl font-bold text-slate-900 tracking-tight flex items-center gap-2">
            <RotateCcw className="w-5 h-5 text-teal-600" />
            Sales Returns & Patient Refunds
          </h1>
          <p className="text-xs text-slate-500 mt-1">
            Safely process patient medicine returns, re-stock non-expired batches into inventory, and log refund vouchers.
          </p>
        </div>

        {hasRole(['Admin', 'Pharmacist']) && (
          <button
            onClick={() => setShowModal(true)}
            className="inline-flex items-center gap-2 px-4 py-2.5 bg-gradient-to-r from-teal-600 to-emerald-600 hover:from-teal-700 hover:to-emerald-700 text-white font-bold rounded-xl text-xs shadow-md shadow-teal-600/20 transition"
          >
            <Plus className="w-4 h-4" />
            <span>Process New Return</span>
          </button>
        )}
      </div>

      {message.text && (
        <div
          className={`p-3.5 rounded-xl text-xs font-semibold flex items-center justify-between ${
            message.type === 'error'
              ? 'bg-rose-50 text-rose-700 border border-rose-200'
              : 'bg-emerald-50 text-emerald-800 border border-emerald-200'
          }`}
        >
          <span>{message.text}</span>
          <button onClick={() => setMessage({ type: '', text: '' })}>
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* Returns Table */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 font-bold uppercase text-[10px]">
              <tr>
                <th className="py-3 px-4">Return Voucher</th>
                <th className="py-3 px-4">Original Invoice</th>
                <th className="py-3 px-4">Date & Time</th>
                <th className="py-3 px-4">Processed By</th>
                <th className="py-3 px-4">Return Reason</th>
                <th className="py-3 px-4 text-right">Refund Amount</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {returns.length === 0 ? (
                <tr>
                  <td colSpan="6" className="py-8 text-center text-slate-400">
                    No sales returns recorded.
                  </td>
                </tr>
              ) : (
                returns.map((r) => (
                  <tr key={r.return_id} className="hover:bg-slate-50/80 transition">
                    <td className="py-3 px-4 font-mono font-bold text-slate-800">
                      {r.return_number}
                    </td>
                    <td className="py-3 px-4 font-mono text-teal-700 font-semibold">
                      {r.sale_invoice}
                    </td>
                    <td className="py-3 px-4 text-slate-600">
                      {new Date(r.return_date).toLocaleString()}
                    </td>
                    <td className="py-3 px-4 font-medium text-slate-700">
                      {r.processed_by}
                    </td>
                    <td className="py-3 px-4 text-slate-500 truncate max-w-xs">
                      {r.reason}
                    </td>
                    <td className="py-3 px-4 text-right font-mono font-bold text-rose-600">
                      Rs.{parseFloat(r.total_refund_amount).toFixed(2)}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* MODAL: PROCESS RETURN */}
      {showModal && (
        <div className="fixed inset-0 z-50 overflow-y-auto bg-slate-900/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl shadow-2xl max-w-2xl w-full p-6 border border-slate-200">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <h2 className="font-bold text-slate-900 text-sm">Process Sales Return Voucher</h2>
              <button onClick={() => setShowModal(false)} className="text-slate-400 hover:text-slate-600">
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleSubmitReturn} className="mt-4 space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Select Completed Invoice *</label>
                <select
                  value={selectedSaleId}
                  onChange={(e) => handleSaleSelect(e.target.value)}
                  className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs font-mono"
                >
                  <option value="">-- Choose Sales Invoice --</option>
                  {sales.map((s) => (
                    <option key={s.sale_id} value={s.sale_id}>
                      {s.invoice_number} - {s.customer_name} (Rs. {parseFloat(s.total_amount).toFixed(2)})
                    </option>
                  ))}
                </select>
              </div>

              {selectedSale && (
                <div className="border border-slate-200 rounded-xl overflow-hidden">
                  <div className="bg-slate-50 p-2.5 border-b border-slate-200 font-bold text-xs text-slate-700">
                    Select Items to Restock & Refund
                  </div>
                  <div className="p-3 divide-y divide-slate-100">
                    {returnItems.map((item, idx) => (
                      <div key={idx} className="py-2 flex items-center justify-between text-xs">
                        <div>
                          <div className="font-semibold text-slate-800">{item.medicine_name}</div>
                          <div className="text-[10px] text-slate-400 font-mono">
                            Batch: {item.batch_number} • Sold: {item.sold_quantity} @ Rs.{item.unit_price.toFixed(2)}
                          </div>
                        </div>

                        <div className="flex items-center gap-2">
                          <span className="text-[11px] text-slate-500">Return Qty:</span>
                          <input
                            type="number"
                            min="0"
                            max={item.sold_quantity}
                            value={item.return_quantity}
                            onChange={(e) => handleQuantityChange(idx, e.target.value)}
                            className="w-16 px-2 py-1 bg-slate-50 border border-slate-200 rounded text-xs font-mono text-center font-bold"
                          />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Total Refund Value */}
              <div className="flex justify-between items-center text-sm font-bold bg-slate-50 p-3 rounded-xl border border-slate-200">
                <span>Calculated Refund Due:</span>
                <span className="font-mono text-rose-600 text-base">Rs. {calculateTotalRefund().toFixed(2)}</span>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Reason for Return *</label>
                <input
                  type="text"
                  required
                  value={reason}
                  onChange={(e) => setReason(e.target.value)}
                  placeholder="e.g. Dosage altered by prescribing physician"
                  className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs"
                />
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowModal(false)}
                  className="px-4 py-2 text-xs font-semibold text-slate-600 bg-slate-100 hover:bg-slate-200 rounded-xl transition"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={calculateTotalRefund() === 0}
                  className="px-5 py-2 text-xs font-bold text-white bg-rose-600 hover:bg-rose-700 rounded-xl shadow-md shadow-rose-600/20 transition disabled:opacity-50"
                >
                  Confirm Return & Restock
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default Returns;
