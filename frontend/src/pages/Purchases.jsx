import React, { useState, useEffect } from 'react';
import { 
  PackageCheck, 
  Plus, 
  Search, 
  Truck, 
  Calendar, 
  Trash2, 
  CheckCircle, 
  X,
  FileText
} from 'lucide-react';
import api from '../api/axios';
import { useAuth } from '../context/AuthContext';

const Purchases = () => {
  const { hasRole } = useAuth();
  const [purchases, setPurchases] = useState([]);
  const [suppliers, setSuppliers] = useState([]);
  const [medicines, setMedicines] = useState([]);
  const [loading, setLoading] = useState(true);

  const [showModal, setShowModal] = useState(false);
  const [supplierId, setSupplierId] = useState('');
  const [invoiceNumber, setInvoiceNumber] = useState('');
  const [notes, setNotes] = useState('');
  const [items, setItems] = useState([
    { medicine_id: '', batch_number: '', expiry_date: '', quantity: 100, purchase_price: '' }
  ]);
  const [message, setMessage] = useState({ type: '', text: '' });

  const fetchPurchases = async () => {
    setLoading(true);
    try {
      const [pRes, sRes, mRes] = await Promise.all([
        api.get('/purchases'),
        api.get('/suppliers'),
        api.get('/medicines?active_only=true')
      ]);
      setPurchases(pRes.data);
      setSuppliers(sRes.data);
      setMedicines(mRes.data);
      if (sRes.data.length > 0) setSupplierId(sRes.data[0].supplier_id);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchPurchases();
  }, []);

  const handleAddItemRow = () => {
    setItems([
      ...items,
      { medicine_id: '', batch_number: '', expiry_date: '', quantity: 100, purchase_price: '' }
    ]);
  };

  const handleRemoveItemRow = (idx) => {
    setItems(items.filter((_, i) => i !== idx));
  };

  const handleItemChange = (idx, field, val) => {
    const updated = [...items];
    updated[idx][field] = val;

    // Auto-fill default purchase price if medicine changed
    if (field === 'medicine_id') {
      const med = medicines.find((m) => m.medicine_id === parseInt(val));
      if (med) {
        updated[idx].purchase_price = med.purchase_price;
      }
    }
    setItems(updated);
  };

  const calculateTotal = () => {
    return items.reduce((sum, item) => sum + (parseFloat(item.purchase_price) || 0) * (parseInt(item.quantity) || 0), 0);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (items.some((i) => !i.medicine_id || !i.batch_number || !i.expiry_date || !i.purchase_price)) {
      setMessage({ type: 'error', text: 'Please fill in all line item fields.' });
      return;
    }

    try {
      const payload = {
        supplier_id: parseInt(supplierId),
        invoice_number: invoiceNumber || `PINV-${Date.now().toString().slice(-6)}`,
        notes: notes,
        items: items.map((i) => ({
          medicine_id: parseInt(i.medicine_id),
          batch_number: i.batch_number,
          expiry_date: i.expiry_date,
          quantity: parseInt(i.quantity),
          purchase_price: parseFloat(i.purchase_price),
        }))
      };

      await api.post('/purchases', payload);
      setMessage({ type: 'success', text: 'Purchase order processed & inventory batches created!' });
      setShowModal(false);
      setInvoiceNumber('');
      setNotes('');
      setItems([{ medicine_id: '', batch_number: '', expiry_date: '', quantity: 100, purchase_price: '' }]);
      fetchPurchases();
    } catch (err) {
      setMessage({ type: 'error', text: err.response?.data?.detail || 'Failed to process purchase' });
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-white p-6 rounded-2xl border border-slate-200 shadow-sm">
        <div>
          <h1 className="text-xl font-bold text-slate-900 tracking-tight flex items-center gap-2">
            <PackageCheck className="w-5 h-5 text-teal-600" />
            Supply Procurement & Purchase Orders
          </h1>
          <p className="text-xs text-slate-500 mt-1">
            Receive incoming shipments, automatically generate batch records, and update warehouse stock.
          </p>
        </div>

        {hasRole(['Admin', 'Pharmacist']) && (
          <button
            onClick={() => setShowModal(true)}
            className="inline-flex items-center gap-2 px-4 py-2.5 bg-gradient-to-r from-teal-600 to-emerald-600 hover:from-teal-700 hover:to-emerald-700 text-white font-bold rounded-xl text-xs shadow-md shadow-teal-600/20 transition"
          >
            <Plus className="w-4 h-4" />
            <span>Create Purchase Order</span>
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

      {/* Purchases Table */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 font-bold uppercase text-[10px]">
              <tr>
                <th className="py-3 px-4">Invoice #</th>
                <th className="py-3 px-4">Distributor / Supplier</th>
                <th className="py-3 px-4">Date Received</th>
                <th className="py-3 px-4 text-center">Items Received</th>
                <th className="py-3 px-4 text-right">Total Procurement</th>
                <th className="py-3 px-4 text-center">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {purchases.map((p) => (
                <tr key={p.purchase_id} className="hover:bg-slate-50/80 transition">
                  <td className="py-3 px-4 font-mono font-bold text-slate-800">
                    {p.invoice_number}
                  </td>
                  <td className="py-3 px-4">
                    <div className="font-semibold text-slate-900">{p.supplier_name}</div>
                    <div className="text-[10px] text-slate-400">Received by: {p.user_name}</div>
                  </td>
                  <td className="py-3 px-4 text-slate-600">
                    {new Date(p.purchase_date).toLocaleDateString()}
                  </td>
                  <td className="py-3 px-4 text-center">
                    <span className="font-bold text-slate-800 font-mono">
                      {p.details.reduce((sum, d) => sum + d.quantity, 0)}
                    </span>
                    <span className="text-[10px] text-slate-400 block">{p.details.length} line items</span>
                  </td>
                  <td className="py-3 px-4 text-right font-mono font-bold text-teal-700">
                    Rs.{parseFloat(p.total_amount).toLocaleString()}
                  </td>
                  <td className="py-3 px-4 text-center">
                    <span className="px-2.5 py-0.5 rounded-full text-[10px] font-bold bg-emerald-100 text-emerald-800">
                      {p.status}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* MODAL: NEW PURCHASE */}
      {showModal && (
        <div className="fixed inset-0 z-50 overflow-y-auto bg-slate-900/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl shadow-2xl max-w-3xl w-full p-6 border border-slate-200">
            <div className="flex items-center justify-between pb-4 border-b border-slate-100">
              <h2 className="font-bold text-slate-900 text-base">New Supply Procurement (Purchase Order)</h2>
              <button onClick={() => setShowModal(false)} className="text-slate-400 hover:text-slate-600">
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleSubmit} className="mt-4 space-y-4">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Distributor / Supplier *</label>
                  <select
                    value={supplierId}
                    onChange={(e) => setSupplierId(e.target.value)}
                    className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs"
                  >
                    {suppliers.map((s) => (
                      <option key={s.supplier_id} value={s.supplier_id}>
                        {s.name} ({s.payment_terms})
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Invoice Number *</label>
                  <input
                    type="text"
                    required
                    value={invoiceNumber}
                    onChange={(e) => setInvoiceNumber(e.target.value)}
                    placeholder="e.g. PINV-2026-099"
                    className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs font-mono"
                  />
                </div>
              </div>

              {/* Line Items Table */}
              <div className="border border-slate-200 rounded-xl overflow-hidden">
                <div className="bg-slate-50 p-2.5 border-b border-slate-200 flex justify-between items-center text-xs font-bold text-slate-700">
                  <span>Procurement Line Items</span>
                  <button
                    type="button"
                    onClick={handleAddItemRow}
                    className="inline-flex items-center gap-1 text-[11px] text-teal-600 hover:text-teal-700 font-semibold"
                  >
                    <Plus className="w-3.5 h-3.5" />
                    Add Another Row
                  </button>
                </div>

                <div className="p-3 space-y-2 max-h-60 overflow-y-auto">
                  {items.map((row, idx) => (
                    <div key={idx} className="grid grid-cols-12 gap-2 items-center bg-slate-50/50 p-2 rounded-lg border border-slate-100">
                      <div className="col-span-4">
                        <select
                          required
                          value={row.medicine_id}
                          onChange={(e) => handleItemChange(idx, 'medicine_id', e.target.value)}
                          className="w-full px-2 py-1.5 bg-white border border-slate-200 rounded text-xs"
                        >
                          <option value="">Select Medicine</option>
                          {medicines.map((m) => (
                            <option key={m.medicine_id} value={m.medicine_id}>
                              {m.name} ({m.strength})
                            </option>
                          ))}
                        </select>
                      </div>

                      <div className="col-span-2">
                        <input
                          type="text"
                          required
                          placeholder="Batch #"
                          value={row.batch_number}
                          onChange={(e) => handleItemChange(idx, 'batch_number', e.target.value)}
                          className="w-full px-2 py-1.5 bg-white border border-slate-200 rounded text-xs font-mono"
                        />
                      </div>

                      <div className="col-span-3">
                        <input
                          type="date"
                          required
                          value={row.expiry_date}
                          onChange={(e) => handleItemChange(idx, 'expiry_date', e.target.value)}
                          className="w-full px-2 py-1.5 bg-white border border-slate-200 rounded text-xs"
                        />
                      </div>

                      <div className="col-span-1">
                        <input
                          type="number"
                          required
                          min="1"
                          placeholder="Qty"
                          value={row.quantity}
                          onChange={(e) => handleItemChange(idx, 'quantity', e.target.value)}
                          className="w-full px-1.5 py-1.5 bg-white border border-slate-200 rounded text-xs font-mono text-center"
                        />
                      </div>

                      <div className="col-span-1">
                        <input
                          type="number"
                          step="0.01"
                          required
                          placeholder="Cost"
                          value={row.purchase_price}
                          onChange={(e) => handleItemChange(idx, 'purchase_price', e.target.value)}
                          className="w-full px-1.5 py-1.5 bg-white border border-slate-200 rounded text-xs font-mono"
                        />
                      </div>

                      <div className="col-span-1 text-center">
                        {items.length > 1 && (
                          <button
                            type="button"
                            onClick={() => handleRemoveItemRow(idx)}
                            className="p-1 text-slate-400 hover:text-rose-600 transition"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Total Summary */}
              <div className="flex justify-between items-center text-sm font-bold bg-slate-50 p-3 rounded-xl border border-slate-200">
                <span>Calculated Total Spend:</span>
                <span className="font-mono text-teal-700 text-base">Rs. {calculateTotal().toLocaleString()}</span>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Notes / Consignment Details</label>
                <input
                  type="text"
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  placeholder="e.g. Received intact under refrigerated conditions"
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
                  className="px-5 py-2 text-xs font-bold text-white bg-teal-600 hover:bg-teal-700 rounded-xl shadow-md shadow-teal-600/20 transition"
                >
                  Submit & Restock Batches
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default Purchases;
