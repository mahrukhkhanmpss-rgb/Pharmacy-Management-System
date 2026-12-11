import React, { useState, useEffect, useRef } from 'react';
import { 
  Search, 
  Barcode, 
  ShoppingCart, 
  Plus, 
  Minus, 
  Trash2, 
  User, 
  CreditCard, 
  Banknote, 
  Award, 
  CheckCircle, 
  AlertCircle,
  Pill,
  Sparkles
} from 'lucide-react';
import api from '../api/axios';
import ReceiptModal from '../components/ReceiptModal';

const POS = () => {
  const [medicines, setMedicines] = useState([]);
  const [customers, setCustomers] = useState([]);
  const [search, setSearch] = useState('');
  const [barcodeQuery, setBarcodeQuery] = useState('');
  const [cart, setCart] = useState([]);
  const [selectedCustomerId, setSelectedCustomerId] = useState('');
  const [paymentMethod, setPaymentMethod] = useState('Cash');
  const [discount, setDiscount] = useState(0);
  const [paidAmount, setPaidAmount] = useState('');
  const [notes, setNotes] = useState('');
  const [redeemPoints, setRedeemPoints] = useState(0);

  const [loading, setLoading] = useState(false);
  const [checkoutLoading, setCheckoutLoading] = useState(false);
  const [error, setError] = useState('');
  const [completedSale, setCompletedSale] = useState(null);
  const [showReceipt, setShowReceipt] = useState(false);

  const barcodeInputRef = useRef(null);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [medsRes, custRes] = await Promise.all([
        api.get('/medicines?active_only=true'),
        api.get('/customers')
      ]);
      setMedicines(medsRes.data);
      setCustomers(custRes.data);
    } catch (err) {
      console.error('Error loading POS data', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  // Barcode quick scan
  const handleBarcodeSubmit = async (e) => {
    e.preventDefault();
    if (!barcodeQuery.trim()) return;

    try {
      const res = await api.get(`/medicines/barcode/${barcodeQuery.trim()}`);
      addToCart(res.data);
      setBarcodeQuery('');
    } catch (err) {
      setError(err.response?.data?.detail || `No medicine found for barcode: ${barcodeQuery}`);
      setTimeout(() => setError(''), 4000);
    }
  };

  const addToCart = (med) => {
    if (med.total_stock <= 0) {
      setError(`'${med.name}' is currently OUT OF STOCK.`);
      setTimeout(() => setError(''), 3000);
      return;
    }

    const existingIndex = cart.findIndex((item) => item.medicine_id === med.medicine_id);
    if (existingIndex > -1) {
      const currentQty = cart[existingIndex].quantity;
      if (currentQty + 1 > med.total_stock) {
        setError(`Cannot add more. Only ${med.total_stock} units available in stock.`);
        setTimeout(() => setError(''), 3000);
        return;
      }
      const updated = [...cart];
      updated[existingIndex].quantity += 1;
      setCart(updated);
    } else {
      setCart([
        ...cart,
        {
          medicine_id: med.medicine_id,
          name: med.name,
          generic_name: med.generic_name,
          unit_price: parseFloat(med.selling_price),
          quantity: 1,
          total_stock: med.total_stock,
          dosage_form: med.dosage_form,
          strength: med.strength,
        }
      ]);
    }
  };

  const updateQuantity = (medicine_id, delta) => {
    setCart((prev) =>
      prev
        .map((item) => {
          if (item.medicine_id === medicine_id) {
            const newQty = item.quantity + delta;
            if (newQty > item.total_stock) {
              setError(`Maximum available stock reached (${item.total_stock} units)`);
              setTimeout(() => setError(''), 3000);
              return item;
            }
            return newQty > 0 ? { ...item, quantity: newQty } : null;
          }
          return item;
        })
        .filter(Boolean)
    );
  };

  const removeItem = (medicine_id) => {
    setCart(cart.filter((item) => item.medicine_id !== medicine_id));
  };

  // Calculations
  const subtotal = cart.reduce((sum, item) => sum + item.unit_price * item.quantity, 0);
  const loyaltyDiscountValue = redeemPoints; // 1 point = 1 PKR discount
  const totalDiscount = (parseFloat(discount) || 0) + loyaltyDiscountValue;
  const grandTotal = Math.max(0, subtotal - totalDiscount);
  const changeDue = Math.max(0, (parseFloat(paidAmount) || 0) - grandTotal);

  const selectedCustomer = customers.find((c) => c.customer_id === parseInt(selectedCustomerId));

  const handleCheckout = async () => {
    if (cart.length === 0) {
      setError('Cart is empty. Please add items to checkout.');
      return;
    }

    const numericPaid = parseFloat(paidAmount) || 0;
    if (numericPaid < grandTotal) {
      setError(`Payment received (Rs. ${numericPaid.toFixed(2)}) is less than total due (Rs. ${grandTotal.toFixed(2)}).`);
      return;
    }

    setCheckoutLoading(true);
    setError('');

    try {
      const payload = {
        customer_id: selectedCustomerId ? parseInt(selectedCustomerId) : null,
        payment_method: paymentMethod,
        discount_amount: parseFloat(discount) || 0,
        tax_amount: 0,
        paid_amount: numericPaid,
        notes: notes,
        redeem_loyalty_points: redeemPoints,
        items: cart.map((item) => ({
          medicine_id: item.medicine_id,
          quantity: item.quantity,
          unit_price: item.unit_price,
        }))
      };

      const res = await api.post('/sales/checkout', payload);
      setCompletedSale(res.data);
      setShowReceipt(true);

      // Reset Form & Refetch
      setCart([]);
      setDiscount(0);
      setPaidAmount('');
      setNotes('');
      setRedeemPoints(0);
      setSelectedCustomerId('');
      fetchData();
    } catch (err) {
      setError(err.response?.data?.detail || 'Transaction failed. Please check stock and batch availability.');
    } finally {
      setCheckoutLoading(false);
    }
  };

  const filteredMedicines = medicines.filter(
    (m) =>
      m.name.toLowerCase().includes(search.toLowerCase()) ||
      m.generic_name.toLowerCase().includes(search.toLowerCase()) ||
      m.barcode.includes(search) ||
      m.sku.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 h-[calc(100vh-8rem)]">
      {/* LEFT: Medicine Catalog & Search (7 Cols) */}
      <div className="lg:col-span-7 flex flex-col bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        {/* Search Header */}
        <div className="p-4 border-b border-slate-100 space-y-3">
          <div className="flex gap-2">
            {/* Standard Search */}
            <div className="relative flex-1">
              <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search by brand name, generic formula, SKU..."
                className="w-full pl-10 pr-4 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-800 focus:outline-none focus:ring-2 focus:ring-teal-500 focus:bg-white transition"
              />
            </div>

            {/* Barcode Search Form */}
            <form onSubmit={handleBarcodeSubmit} className="flex gap-1.5 w-44">
              <div className="relative flex-1">
                <Barcode className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
                <input
                  ref={barcodeInputRef}
                  type="text"
                  value={barcodeQuery}
                  onChange={(e) => setBarcodeQuery(e.target.value)}
                  placeholder="Scan Barcode"
                  className="w-full pl-9 pr-3 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs font-mono text-slate-800 focus:outline-none focus:ring-2 focus:ring-teal-500 focus:bg-white transition"
                />
              </div>
            </form>
          </div>

          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>Showing {filteredMedicines.length} Medicines</span>
            <span className="text-[11px] text-teal-600 font-semibold flex items-center gap-1">
              <Sparkles className="w-3.5 h-3.5" />
              FEFO Earliest Expiry Batch Selection Active
            </span>
          </div>
        </div>

        {/* Medicines Grid */}
        <div className="flex-1 overflow-y-auto p-4 grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
          {filteredMedicines.map((med) => {
            const isOutOfStock = med.total_stock <= 0;
            return (
              <div
                key={med.medicine_id}
                onClick={() => !isOutOfStock && addToCart(med)}
                className={`p-3.5 rounded-xl border text-left transition flex flex-col justify-between select-none ${
                  isOutOfStock
                    ? 'bg-slate-50 border-slate-200 opacity-60 cursor-not-allowed'
                    : 'bg-white border-slate-200 hover:border-teal-400 hover:shadow-md cursor-pointer hover:bg-teal-50/20'
                }`}
              >
                <div>
                  <div className="flex items-start justify-between gap-1">
                    <span className="font-bold text-xs text-slate-900 leading-snug">{med.name}</span>
                    <span className="text-[10px] px-1.5 py-0.5 rounded font-mono bg-slate-100 text-slate-600 shrink-0">
                      {med.dosage_form}
                    </span>
                  </div>
                  <p className="text-[10px] text-slate-500 line-clamp-1 mt-0.5">{med.generic_name}</p>
                  <p className="text-[10px] text-slate-400 font-mono mt-0.5">{med.strength}</p>
                </div>

                <div className="mt-3 pt-2 border-t border-slate-100 flex items-center justify-between">
                  <div className="font-mono font-bold text-xs text-teal-700">
                    Rs.{parseFloat(med.selling_price).toFixed(2)}
                  </div>
                  <span
                    className={`text-[10px] font-semibold px-2 py-0.5 rounded-full ${
                      med.total_stock <= 0
                        ? 'bg-rose-100 text-rose-700'
                        : med.total_stock <= med.reorder_level
                        ? 'bg-amber-100 text-amber-800'
                        : 'bg-emerald-100 text-emerald-800'
                    }`}
                  >
                    {med.total_stock > 0 ? `${med.total_stock} in stock` : 'Out of Stock'}
                  </span>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* RIGHT: Active Cart, Customer & Checkout (5 Cols) */}
      <div className="lg:col-span-5 flex flex-col bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        {/* Cart Header */}
        <div className="p-4 bg-slate-50 border-b border-slate-100 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <ShoppingCart className="w-5 h-5 text-teal-600" />
            <h2 className="font-bold text-slate-900 text-sm">Checkout Order</h2>
          </div>
          <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-teal-100 text-teal-800">
            {cart.reduce((total, i) => total + i.quantity, 0)} Items
          </span>
        </div>

        {error && (
          <div className="m-3 p-3 bg-rose-50 border border-rose-200 text-rose-700 rounded-xl text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {/* Cart Line Items */}
        <div className="flex-1 overflow-y-auto p-4 divide-y divide-slate-100">
          {cart.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-slate-400 gap-2">
              <ShoppingCart className="w-8 h-8 text-slate-300" />
              <p className="text-xs">Cart is empty. Select medicines from catalog.</p>
            </div>
          ) : (
            cart.map((item) => (
              <div key={item.medicine_id} className="py-2.5 flex items-center justify-between gap-2">
                <div className="min-w-0 flex-1">
                  <div className="font-semibold text-xs text-slate-900 truncate">{item.name}</div>
                  <div className="text-[10px] text-slate-500 font-mono">
                    Rs.{item.unit_price.toFixed(2)} × {item.quantity} = Rs.{(item.unit_price * item.quantity).toFixed(2)}
                  </div>
                </div>

                <div className="flex items-center gap-2">
                  <div className="flex items-center border border-slate-200 rounded-lg bg-slate-50 overflow-hidden">
                    <button
                      onClick={() => updateQuantity(item.medicine_id, -1)}
                      className="p-1 hover:bg-slate-200 text-slate-600 transition"
                    >
                      <Minus className="w-3 h-3" />
                    </button>
                    <span className="px-2 font-mono font-bold text-xs text-slate-800">{item.quantity}</span>
                    <button
                      onClick={() => updateQuantity(item.medicine_id, 1)}
                      className="p-1 hover:bg-slate-200 text-slate-600 transition"
                    >
                      <Plus className="w-3 h-3" />
                    </button>
                  </div>
                  <button
                    onClick={() => removeItem(item.medicine_id)}
                    className="p-1 text-slate-400 hover:text-rose-600 transition"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            ))
          )}
        </div>

        {/* Customer & Billing Form */}
        <div className="p-4 bg-slate-50 border-t border-slate-200 space-y-3">
          {/* Customer Selection */}
          <div className="flex gap-2">
            <div className="relative flex-1">
              <User className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
              <select
                value={selectedCustomerId}
                onChange={(e) => {
                  setSelectedCustomerId(e.target.value);
                  setRedeemPoints(0);
                }}
                className="w-full pl-9 pr-3 py-2 bg-white border border-slate-200 rounded-xl text-xs text-slate-800 focus:outline-none focus:ring-2 focus:ring-teal-500"
              >
                <option value="">Walk-in Customer (General)</option>
                {customers.map((c) => (
                  <option key={c.customer_id} value={c.customer_id}>
                    {c.name} ({c.phone}) - {c.loyalty_points} pts
                  </option>
                ))}
              </select>
            </div>
          </div>

          {/* Loyalty Points Redemption option */}
          {selectedCustomer && selectedCustomer.loyalty_points > 0 && (
            <div className="p-2.5 bg-teal-50 border border-teal-200 rounded-xl flex items-center justify-between text-xs">
              <div className="flex items-center gap-1.5 text-teal-800">
                <Award className="w-4 h-4 text-teal-600" />
                <span>Points: <strong>{selectedCustomer.loyalty_points}</strong></span>
              </div>
              <div className="flex items-center gap-1">
                <input
                  type="number"
                  min="0"
                  max={selectedCustomer.loyalty_points}
                  value={redeemPoints}
                  onChange={(e) => setRedeemPoints(Math.min(selectedCustomer.loyalty_points, Math.max(0, parseInt(e.target.value) || 0)))}
                  placeholder="Redeem pts"
                  className="w-20 px-2 py-1 bg-white border border-teal-300 rounded text-xs font-mono"
                />
                <span className="text-[10px] text-teal-700">pts</span>
              </div>
            </div>
          )}

          {/* Payment Method & Discount */}
          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="block text-[10px] font-bold text-slate-500 uppercase mb-1">Payment Method</label>
              <select
                value={paymentMethod}
                onChange={(e) => setPaymentMethod(e.target.value)}
                className="w-full px-3 py-2 bg-white border border-slate-200 rounded-xl text-xs text-slate-800 focus:outline-none focus:ring-2 focus:ring-teal-500"
              >
                <option value="Cash">Cash</option>
                <option value="Card">Credit / Debit Card</option>
                <option value="Online">Online / EasyPaisa / JazzCash</option>
                <option value="LoyaltyPoints">Full Loyalty Points</option>
              </select>
            </div>

            <div>
              <label className="block text-[10px] font-bold text-slate-500 uppercase mb-1">Discount (Rs.)</label>
              <input
                type="number"
                min="0"
                value={discount}
                onChange={(e) => setDiscount(e.target.value)}
                placeholder="0.00"
                className="w-full px-3 py-2 bg-white border border-slate-200 rounded-xl text-xs text-slate-800 font-mono focus:outline-none focus:ring-2 focus:ring-teal-500"
              />
            </div>
          </div>

          {/* Paid Amount */}
          <div>
            <label className="block text-[10px] font-bold text-slate-500 uppercase mb-1">
              Amount Paid by Customer (Rs.)
            </label>
            <input
              type="number"
              min="0"
              step="any"
              value={paidAmount}
              onChange={(e) => setPaidAmount(e.target.value)}
              placeholder={`Enter amount (Minimum: Rs. ${grandTotal.toFixed(2)})`}
              className="w-full px-3 py-2 bg-white border border-slate-300 rounded-xl text-xs font-mono font-bold text-slate-900 focus:outline-none focus:ring-2 focus:ring-teal-500"
            />
          </div>

          {/* Totals & Change */}
          <div className="border-t border-slate-200 pt-2 space-y-1 text-xs">
            <div className="flex justify-between text-slate-500">
              <span>Subtotal:</span>
              <span className="font-mono">Rs. {subtotal.toFixed(2)}</span>
            </div>
            {totalDiscount > 0 && (
              <div className="flex justify-between text-emerald-600 font-medium">
                <span>Total Discount:</span>
                <span className="font-mono">-Rs. {totalDiscount.toFixed(2)}</span>
              </div>
            )}
            <div className="flex justify-between text-sm font-bold text-slate-900 border-t border-slate-200 pt-1">
              <span>Total Payable:</span>
              <span className="font-mono text-teal-700">Rs. {grandTotal.toFixed(2)}</span>
            </div>
            {parseFloat(paidAmount) >= grandTotal && (
              <div className="flex justify-between text-xs font-semibold text-emerald-600">
                <span>Change Return:</span>
                <span className="font-mono">Rs. {changeDue.toFixed(2)}</span>
              </div>
            )}
          </div>

          {/* Action Buttons */}
          <div className="pt-2">
            <button
              onClick={handleCheckout}
              disabled={checkoutLoading || cart.length === 0}
              className="w-full py-3 bg-gradient-to-r from-teal-600 to-emerald-600 hover:from-teal-700 hover:to-emerald-700 text-white font-bold rounded-xl text-xs shadow-md shadow-teal-600/25 transition flex items-center justify-center gap-2 disabled:opacity-50"
            >
              {checkoutLoading ? (
                <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
              ) : (
                <>
                  <CheckCircle className="w-4 h-4" />
                  <span>Complete Transaction & Print Receipt</span>
                </>
              )}
            </button>
          </div>
        </div>
      </div>

      {/* Invoice Receipt Modal */}
      <ReceiptModal
        isOpen={showReceipt}
        onClose={() => setShowReceipt(false)}
        saleData={completedSale}
      />
    </div>
  );
};

export default POS;
