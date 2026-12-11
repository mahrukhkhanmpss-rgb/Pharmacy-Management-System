import React, { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { 
  Pill, 
  Search, 
  Plus, 
  Filter, 
  AlertTriangle, 
  Edit3, 
  Trash2, 
  Sliders, 
  CheckCircle, 
  X,
  Layers,
  Sparkles,
  Barcode
} from 'lucide-react';
import api from '../api/axios';
import { useAuth } from '../context/AuthContext';

const Inventory = () => {
  const { hasRole } = useAuth();
  const [searchParams] = useSearchParams();
  const [medicines, setMedicines] = useState([]);
  const [categories, setCategories] = useState([]);
  const [search, setSearch] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('');
  const [filterLowStock, setFilterLowStock] = useState(false);
  const [loading, setLoading] = useState(true);

  // Modals
  const [showAddModal, setShowAddModal] = useState(false);
  const [showAdjustModal, setShowAdjustModal] = useState(false);
  const [selectedMed, setSelectedMed] = useState(null);
  const [batchesForMed, setBatchesForMed] = useState([]);

  // Forms
  const [newMed, setNewMed] = useState({
    sku: '',
    barcode: '',
    name: '',
    generic_name: '',
    category_id: 1,
    dosage_form: 'Tablet',
    strength: '',
    unit_of_measure: 'Pack of 10',
    purchase_price: '',
    selling_price: '',
    reorder_level: 15,
    initial_stock: 0,
    batch_number: '',
    expiry_date: '',
    storage_temperature: 'Room Temperature (15-25 C)',
    is_prescription_required: false,
  });

  const [adjustment, setAdjustment] = useState({
    batch_id: '',
    change_type: 'AUDIT',
    quantity: 0,
    reason: '',
  });

  const [message, setMessage] = useState({ type: '', text: '' });

  const fetchInventory = async () => {
    setLoading(true);
    try {
      const [medsRes, catsRes] = await Promise.all([
        api.get('/medicines?active_only=true'),
        api.get('/categories')
      ]);
      setMedicines(medsRes.data);
      setCategories(catsRes.data);
    } catch (err) {
      console.error('Error fetching inventory', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchInventory();
    if (searchParams.get('filter') === 'low-stock') {
      setFilterLowStock(true);
    }
  }, [searchParams]);

  const handleCreateMedicine = async (e) => {
    e.preventDefault();
    try {
      await api.post('/medicines', {
        ...newMed,
        category_id: parseInt(newMed.category_id),
        purchase_price: parseFloat(newMed.purchase_price),
        selling_price: parseFloat(newMed.selling_price),
        reorder_level: parseInt(newMed.reorder_level),
        initial_stock: parseInt(newMed.initial_stock) || 0,
        expiry_date: newMed.expiry_date || null,
        batch_number: newMed.batch_number || null,
      });
      setMessage({ type: 'success', text: `Medicine '${newMed.name}' created successfully!` });
      setShowAddModal(false);
      fetchInventory();
    } catch (err) {
      setMessage({ type: 'error', text: err.response?.data?.detail || 'Failed to create medicine' });
    }
  };

  const openAdjustModal = async (med) => {
    setSelectedMed(med);
    try {
      const res = await api.get(`/medicines/${med.medicine_id}`);
      setBatchesForMed(res.data.batches);
      if (res.data.batches.length > 0) {
        setAdjustment({
          batch_id: res.data.batches[0].batch_id,
          change_type: 'AUDIT',
          quantity: 0,
          reason: 'Routine stock reconciliation audit',
        });
      }
      setShowAdjustModal(true);
    } catch (err) {
      console.error(err);
    }
  };

  const handleAdjustSubmit = async (e) => {
    e.preventDefault();
    if (!adjustment.batch_id) return;
    try {
      await api.post('/medicines/adjust-stock', {
        batch_id: parseInt(adjustment.batch_id),
        medicine_id: selectedMed.medicine_id,
        change_type: adjustment.change_type,
        quantity: parseInt(adjustment.quantity),
        reason: adjustment.reason,
      });
      setMessage({ type: 'success', text: 'Stock quantity adjusted successfully!' });
      setShowAdjustModal(false);
      fetchInventory();
    } catch (err) {
      setMessage({ type: 'error', text: err.response?.data?.detail || 'Adjustment failed' });
    }
  };

  const handleDelete = async (med) => {
    if (!window.confirm(`Are you sure you want to remove '${med.name}'?`)) return;
    try {
      const res = await api.delete(`/medicines/${med.medicine_id}`);
      setMessage({ type: 'success', text: res.data.message });
      fetchInventory();
    } catch (err) {
      setMessage({ type: 'error', text: err.response?.data?.detail || 'Delete failed' });
    }
  };

  const filtered = medicines.filter((m) => {
    const matchesSearch =
      m.name.toLowerCase().includes(search.toLowerCase()) ||
      m.generic_name.toLowerCase().includes(search.toLowerCase()) ||
      m.barcode.includes(search) ||
      m.sku.toLowerCase().includes(search.toLowerCase());
    const matchesCat = selectedCategory ? m.category_id === parseInt(selectedCategory) : true;
    const matchesLowStock = filterLowStock ? m.total_stock <= m.reorder_level : true;
    return matchesSearch && matchesCat && matchesLowStock;
  });

  return (
    <div className="space-y-6">
      {/* Top Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-white p-6 rounded-2xl border border-slate-200 shadow-sm">
        <div>
          <h1 className="text-xl font-bold text-slate-900 tracking-tight flex items-center gap-2">
            <Pill className="w-5 h-5 text-teal-600" />
            Medicine Catalog & Stock Inventory
          </h1>
          <p className="text-xs text-slate-500 mt-1">
            Track active inventory, minimum reorder thresholds, batch expirations, and stock valuations.
          </p>
        </div>

        {hasRole(['Admin', 'Pharmacist']) && (
          <button
            onClick={() => setShowAddModal(true)}
            className="inline-flex items-center gap-2 px-4 py-2.5 bg-gradient-to-r from-teal-600 to-emerald-600 hover:from-teal-700 hover:to-emerald-700 text-white font-bold rounded-xl text-xs shadow-md shadow-teal-600/20 transition"
          >
            <Plus className="w-4 h-4" />
            <span>Add New Medicine</span>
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

      {/* Filter and Search Bar */}
      <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-sm flex flex-col md:flex-row gap-3 items-center justify-between">
        <div className="relative w-full md:w-80">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search brand, generic formula, barcode, SKU..."
            className="w-full pl-10 pr-4 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-800 focus:outline-none focus:ring-2 focus:ring-teal-500 focus:bg-white transition"
          />
        </div>

        <div className="flex flex-wrap items-center gap-2 w-full md:w-auto">
          {/* Category Dropdown */}
          <select
            value={selectedCategory}
            onChange={(e) => setSelectedCategory(e.target.value)}
            className="px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-800 focus:outline-none focus:ring-2 focus:ring-teal-500"
          >
            <option value="">All Drug Categories</option>
            {categories.map((c) => (
              <option key={c.category_id} value={c.category_id}>
                {c.name}
              </option>
            ))}
          </select>

          {/* Low Stock Toggle */}
          <button
            onClick={() => setFilterLowStock(!filterLowStock)}
            className={`px-3 py-2 rounded-xl text-xs font-semibold border transition flex items-center gap-1.5 ${
              filterLowStock
                ? 'bg-amber-500 text-white border-amber-500 shadow-sm'
                : 'bg-slate-50 text-slate-600 border-slate-200 hover:bg-slate-100'
            }`}
          >
            <AlertTriangle className="w-3.5 h-3.5" />
            <span>Low Stock Deficit</span>
          </button>
        </div>
      </div>

      {/* Inventory Table */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 font-bold uppercase text-[10px]">
              <tr>
                <th className="py-3 px-4">Medicine Info</th>
                <th className="py-3 px-4">Category</th>
                <th className="py-3 px-4">Dosage / Form</th>
                <th className="py-3 px-4 text-right">Cost Price</th>
                <th className="py-3 px-4 text-right">Retail Price</th>
                <th className="py-3 px-4 text-center">Stock Level</th>
                <th className="py-3 px-4 text-center">Status</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {filtered.length === 0 ? (
                <tr>
                  <td colSpan="8" className="py-8 text-center text-slate-400">
                    No medicines match the selected filter criteria.
                  </td>
                </tr>
              ) : (
                filtered.map((m) => {
                  const isLow = m.total_stock <= m.reorder_level;
                  const isOut = m.total_stock <= 0;
                  return (
                    <tr key={m.medicine_id} className="hover:bg-slate-50/80 transition">
                      <td className="py-3 px-4">
                        <div className="font-bold text-slate-900 text-xs">{m.name}</div>
                        <div className="text-[11px] text-slate-500">{m.generic_name}</div>
                        <div className="text-[10px] text-slate-400 font-mono mt-0.5 flex gap-2">
                          <span>SKU: {m.sku}</span>
                          <span>•</span>
                          <span>Bar: {m.barcode}</span>
                        </div>
                      </td>
                      <td className="py-3 px-4">
                        <span className="px-2 py-0.5 rounded-full bg-slate-100 text-slate-700 font-medium text-[11px]">
                          {m.category_name}
                        </span>
                      </td>
                      <td className="py-3 px-4">
                        <div className="font-semibold text-slate-700">{m.dosage_form}</div>
                        <div className="text-[10px] text-slate-500">{m.strength}</div>
                      </td>
                      <td className="py-3 px-4 text-right font-mono text-slate-600">
                        Rs.{parseFloat(m.purchase_price).toFixed(2)}
                      </td>
                      <td className="py-3 px-4 text-right font-mono font-bold text-slate-900">
                        Rs.{parseFloat(m.selling_price).toFixed(2)}
                      </td>
                      <td className="py-3 px-4 text-center">
                        <span className="font-bold text-sm text-slate-900">{m.total_stock}</span>
                        <div className="text-[10px] text-slate-400">Min: {m.reorder_level}</div>
                      </td>
                      <td className="py-3 px-4 text-center">
                        <span
                          className={`inline-block px-2.5 py-0.5 rounded-full text-[10px] font-bold ${
                            isOut
                              ? 'bg-rose-100 text-rose-700'
                              : isLow
                              ? 'bg-amber-100 text-amber-800'
                              : 'bg-emerald-100 text-emerald-800'
                          }`}
                        >
                          {isOut ? 'Out of Stock' : isLow ? 'Low Stock' : 'Optimal'}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-right">
                        <div className="inline-flex items-center gap-1.5">
                          <button
                            onClick={() => openAdjustModal(m)}
                            title="Adjust Stock / Audit"
                            className="p-1.5 text-slate-500 hover:text-teal-600 hover:bg-teal-50 rounded-lg transition"
                          >
                            <Sliders className="w-4 h-4" />
                          </button>
                          {hasRole(['Admin']) && (
                            <button
                              onClick={() => handleDelete(m)}
                              title="Delete or Deactivate"
                              className="p-1.5 text-slate-400 hover:text-rose-600 hover:bg-rose-50 rounded-lg transition"
                            >
                              <Trash2 className="w-4 h-4" />
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* MODAL: ADD MEDICINE */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 overflow-y-auto bg-slate-900/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl shadow-2xl max-w-xl w-full p-6 border border-slate-200">
            <div className="flex items-center justify-between pb-4 border-b border-slate-100">
              <h2 className="font-bold text-slate-900 text-base">Add New Medicine to Catalog</h2>
              <button onClick={() => setShowAddModal(false)} className="text-slate-400 hover:text-slate-600">
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleCreateMedicine} className="mt-4 space-y-4">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Brand Name *</label>
                  <input
                    type="text"
                    required
                    value={newMed.name}
                    onChange={(e) => setNewMed({ ...newMed, name: e.target.value })}
                    placeholder="e.g. Augmentin 625mg"
                    className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Generic Name / Formula *</label>
                  <input
                    type="text"
                    required
                    value={newMed.generic_name}
                    onChange={(e) => setNewMed({ ...newMed, generic_name: e.target.value })}
                    placeholder="e.g. Amoxicillin + Clavulanic"
                    className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">SKU Code *</label>
                  <input
                    type="text"
                    required
                    value={newMed.sku}
                    onChange={(e) => setNewMed({ ...newMed, sku: e.target.value })}
                    placeholder="e.g. MED-AUG-625"
                    className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs font-mono"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Barcode *</label>
                  <input
                    type="text"
                    required
                    value={newMed.barcode}
                    onChange={(e) => setNewMed({ ...newMed, barcode: e.target.value })}
                    placeholder="e.g. 890100100099"
                    className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs font-mono"
                  />
                </div>
              </div>

              <div className="grid grid-cols-3 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Category *</label>
                  <select
                    value={newMed.category_id}
                    onChange={(e) => setNewMed({ ...newMed, category_id: e.target.value })}
                    className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs"
                  >
                    {categories.map((c) => (
                      <option key={c.category_id} value={c.category_id}>
                        {c.name}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Dosage Form *</label>
                  <select
                    value={newMed.dosage_form}
                    onChange={(e) => setNewMed({ ...newMed, dosage_form: e.target.value })}
                    className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs"
                  >
                    <option value="Tablet">Tablet</option>
                    <option value="Capsule">Capsule</option>
                    <option value="Syrup">Syrup</option>
                    <option value="Injection">Injection</option>
                    <option value="Ointment">Ointment</option>
                    <option value="Inhaler">Inhaler</option>
                    <option value="Drops">Drops</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Strength *</label>
                  <input
                    type="text"
                    required
                    value={newMed.strength}
                    onChange={(e) => setNewMed({ ...newMed, strength: e.target.value })}
                    placeholder="e.g. 500mg"
                    className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs"
                  />
                </div>
              </div>

              <div className="grid grid-cols-3 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Purchase Price (Rs.) *</label>
                  <input
                    type="number"
                    step="0.01"
                    required
                    value={newMed.purchase_price}
                    onChange={(e) => setNewMed({ ...newMed, purchase_price: e.target.value })}
                    placeholder="0.00"
                    className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs font-mono"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Selling Price (Rs.) *</label>
                  <input
                    type="number"
                    step="0.01"
                    required
                    value={newMed.selling_price}
                    onChange={(e) => setNewMed({ ...newMed, selling_price: e.target.value })}
                    placeholder="0.00"
                    className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs font-mono"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Reorder Level *</label>
                  <input
                    type="number"
                    required
                    value={newMed.reorder_level}
                    onChange={(e) => setNewMed({ ...newMed, reorder_level: e.target.value })}
                    className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs font-mono"
                  />
                </div>
              </div>

              {/* Optional Initial Batch */}
              <div className="p-3 bg-slate-50 border border-slate-200 rounded-xl space-y-3">
                <span className="text-[11px] font-bold text-slate-700 uppercase">Initial Batch Setup (Optional)</span>
                <div className="grid grid-cols-3 gap-2">
                  <input
                    type="text"
                    value={newMed.batch_number}
                    onChange={(e) => setNewMed({ ...newMed, batch_number: e.target.value })}
                    placeholder="Batch No (e.g. B26-01)"
                    className="px-2.5 py-1.5 bg-white border border-slate-200 rounded-lg text-xs font-mono"
                  />
                  <input
                    type="number"
                    value={newMed.initial_stock}
                    onChange={(e) => setNewMed({ ...newMed, initial_stock: e.target.value })}
                    placeholder="Units (e.g. 100)"
                    className="px-2.5 py-1.5 bg-white border border-slate-200 rounded-lg text-xs font-mono"
                  />
                  <input
                    type="date"
                    value={newMed.expiry_date}
                    onChange={(e) => setNewMed({ ...newMed, expiry_date: e.target.value })}
                    className="px-2.5 py-1.5 bg-white border border-slate-200 rounded-lg text-xs"
                  />
                </div>
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowAddModal(false)}
                  className="px-4 py-2 text-xs font-semibold text-slate-600 bg-slate-100 hover:bg-slate-200 rounded-xl transition"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-5 py-2 text-xs font-bold text-white bg-teal-600 hover:bg-teal-700 rounded-xl shadow-md shadow-teal-600/20 transition"
                >
                  Save Medicine
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* MODAL: STOCK ADJUSTMENT */}
      {showAdjustModal && selectedMed && (
        <div className="fixed inset-0 z-50 overflow-y-auto bg-slate-900/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl shadow-2xl max-w-md w-full p-6 border border-slate-200">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <div>
                <h2 className="font-bold text-slate-900 text-sm">Stock Adjustment / Audit</h2>
                <p className="text-xs text-slate-500">{selectedMed.name}</p>
              </div>
              <button onClick={() => setShowAdjustModal(false)} className="text-slate-400 hover:text-slate-600">
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleAdjustSubmit} className="mt-4 space-y-3">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Select Batch *</label>
                <select
                  value={adjustment.batch_id}
                  onChange={(e) => setAdjustment({ ...adjustment, batch_id: e.target.value })}
                  className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs font-mono"
                >
                  {batchesForMed.map((b) => (
                    <option key={b.batch_id} value={b.batch_id}>
                      {b.batch_number} (Exp: {b.expiry_date}) - {b.current_quantity} in stock
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Adjustment Type *</label>
                <select
                  value={adjustment.change_type}
                  onChange={(e) => setAdjustment({ ...adjustment, change_type: e.target.value })}
                  className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs"
                >
                  <option value="AUDIT">AUDIT (Discrepancy reconciliation)</option>
                  <option value="DAMAGE">DAMAGE (Broken or damaged stock)</option>
                  <option value="EXPIRED">EXPIRED (Disposal of expired stock)</option>
                  <option value="CORRECTION">CORRECTION (Manual entry fix)</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Quantity Change (+ for add, - for deduction) *
                </label>
                <input
                  type="number"
                  required
                  value={adjustment.quantity}
                  onChange={(e) => setAdjustment({ ...adjustment, quantity: e.target.value })}
                  placeholder="e.g. -5 or 10"
                  className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs font-mono font-bold"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Reason / Justification *</label>
                <textarea
                  required
                  rows="2"
                  value={adjustment.reason}
                  onChange={(e) => setAdjustment({ ...adjustment, reason: e.target.value })}
                  placeholder="Reason for audit log..."
                  className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs"
                ></textarea>
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowAdjustModal(false)}
                  className="px-4 py-2 text-xs font-semibold text-slate-600 bg-slate-100 hover:bg-slate-200 rounded-xl transition"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-5 py-2 text-xs font-bold text-white bg-teal-600 hover:bg-teal-700 rounded-xl shadow-md shadow-teal-600/20 transition"
                >
                  Commit Adjustment
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default Inventory;
