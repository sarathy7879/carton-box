import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { Button } from './components/ui/button';
import { Input } from './components/ui/input';
import { Label } from './components/ui/label';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from './components/ui/card';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from './components/ui/select';
import { Tabs, TabsContent, TabsList, TabsTrigger } from './components/ui/tabs';
import { Badge } from './components/ui/badge';
import { Textarea } from './components/ui/textarea';
import { Checkbox } from './components/ui/checkbox';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogTrigger } from './components/ui/dialog';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from './components/ui/table';
import { Calendar } from './components/ui/calendar';
import { Popover, PopoverContent, PopoverTrigger } from './components/ui/popover';
import { format } from 'date-fns';
import { CalendarIcon, Plus, Search, Filter, Download, Package, Users, FileText, DollarSign } from 'lucide-react';
import './App.css';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function App() {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(localStorage.getItem('token'));
  const [activeTab, setActiveTab] = useState('orders');
  const [buyers, setBuyers] = useState([]);
  const [orders, setOrders] = useState([]);
  const [bills, setBills] = useState([]);
  
  // Forms state
  const [loginForm, setLoginForm] = useState({ username: '', password: '' });
  const [registerForm, setRegisterForm] = useState({ username: '', email: '', password: '', role: 'user' });
  const [buyerForm, setBuyerForm] = useState({ name: '', company: '', phone: '', address: '', gst: '' });
  const [orderForm, setOrderForm] = useState({
    type: 'box',
    buyer_id: '',
    order_date: new Date(),
    delivery_date: new Date(),
    dimensions: { length: 0, breadth: 0, height: 0 },
    ply: 3,
    gsm_values: [120, 120, 120],
    quality: ['white', 'white', 'white'],
    quantity: 1,
    rate: null,
    print_type: 'none',
    addons: [],
    wastage_percent: 5,
    remarks: ''
  });

  // Configure axios default headers
  useEffect(() => {
    if (token) {
      axios.defaults.headers.common['Authorization'] = `Bearer ${token}`;
      fetchUser();
    }
  }, [token]);

  const fetchUser = async () => {
    try {
      const response = await axios.get(`${API}/me`);
      setUser(response.data);
    } catch (error) {
      console.error('Error fetching user:', error);
      localStorage.removeItem('token');
      setToken(null);
    }
  };

  const fetchBuyers = async () => {
    try {
      const response = await axios.get(`${API}/buyers`);
      setBuyers(response.data);
    } catch (error) {
      console.error('Error fetching buyers:', error);
    }
  };

  const fetchOrders = async () => {
    try {
      const response = await axios.get(`${API}/orders`);
      setOrders(response.data);
    } catch (error) {
      console.error('Error fetching orders:', error);
    }
  };

  const fetchBills = async () => {
    try {
      const response = await axios.get(`${API}/bills`);
      setBills(response.data);
    } catch (error) {
      console.error('Error fetching bills:', error);
    }
  };

  useEffect(() => {
    if (user) {
      fetchBuyers();
      fetchOrders();
      fetchBills();
    }
  }, [user]);

  const handleLogin = async (e) => {
    e.preventDefault();
    try {
      const formData = new FormData();
      formData.append('username', loginForm.username);
      formData.append('password', loginForm.password);
      
      const response = await axios.post(`${API}/token`, formData);
      const newToken = response.data.access_token;
      
      setToken(newToken);
      localStorage.setItem('token', newToken);
      axios.defaults.headers.common['Authorization'] = `Bearer ${newToken}`;
      setLoginForm({ username: '', password: '' });
    } catch (error) {
      alert('Login failed: ' + (error.response?.data?.detail || 'Unknown error'));
    }
  };

  const handleRegister = async (e) => {
    e.preventDefault();
    try {
      await axios.post(`${API}/register`, registerForm);
      alert('Registration successful! Please login.');
      setRegisterForm({ username: '', email: '', password: '', role: 'user' });
    } catch (error) {
      alert('Registration failed: ' + (error.response?.data?.detail || 'Unknown error'));
    }
  };

  const handleLogout = () => {
    setToken(null);
    setUser(null);
    localStorage.removeItem('token');
    delete axios.defaults.headers.common['Authorization'];
  };

  const handleCreateBuyer = async (e) => {
    e.preventDefault();
    try {
      await axios.post(`${API}/buyers`, buyerForm);
      setBuyerForm({ name: '', company: '', phone: '', address: '', gst: '' });
      fetchBuyers();
      alert('Buyer created successfully!');
    } catch (error) {
      alert('Error creating buyer: ' + (error.response?.data?.detail || 'Unknown error'));
    }
  };

  const updatePlyFields = (ply) => {
    const newGsmValues = Array(ply).fill(120);
    const newQuality = Array(ply).fill('white');
    setOrderForm({
      ...orderForm,
      ply,
      gsm_values: newGsmValues,
      quality: newQuality
    });
  };

  const calculateRate = async () => {
    try {
      const response = await axios.post(`${API}/calculate-rate`, {
        dimensions: orderForm.dimensions,
        order_type: orderForm.type,
        gsm_values: orderForm.gsm_values,
        print_type: orderForm.print_type,
        addons: orderForm.addons,
        wastage_percent: orderForm.wastage_percent
      });
      setOrderForm({ ...orderForm, rate: response.data.rate });
    } catch (error) {
      console.error('Error calculating rate:', error);
    }
  };

  const handleCreateOrder = async (e) => {
    e.preventDefault();
    try {
      await axios.post(`${API}/orders`, {
        ...orderForm,
        order_date: orderForm.order_date.toISOString(),
        delivery_date: orderForm.delivery_date.toISOString()
      });
      
      // Reset form
      setOrderForm({
        type: 'box',
        buyer_id: '',
        order_date: new Date(),
        delivery_date: new Date(),
        dimensions: { length: 0, breadth: 0, height: 0 },
        ply: 3,
        gsm_values: [120, 120, 120],
        quality: ['white', 'white', 'white'],
        quantity: 1,
        rate: null,
        print_type: 'none',
        addons: [],
        wastage_percent: 5,
        remarks: ''
      });
      
      fetchOrders();
      alert('Order created successfully!');
    } catch (error) {
      alert('Error creating order: ' + (error.response?.data?.detail || 'Unknown error'));
    }
  };

  const downloadProductionOrderPDF = async (orderId) => {
    try {
      const response = await axios.get(`${API}/orders/${orderId}/production-order-pdf`, {
        responseType: 'blob'
      });
      
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `production_order_${orderId}.pdf`);
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (error) {
      alert('Error downloading PDF: ' + (error.response?.data?.detail || 'Unknown error'));
    }
  };

  if (!token) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-slate-50 to-slate-100 flex items-center justify-center p-4">
        <div className="w-full max-w-md space-y-8">
          <div className="text-center">
            <Package className="mx-auto h-12 w-12 text-slate-800" />
            <h1 className="mt-6 text-3xl font-bold text-slate-900">Carton Manufacturing</h1>
            <p className="mt-2 text-sm text-slate-600">Manage your box and pad orders</p>
          </div>

          <Tabs defaultValue="login" className="w-full">
            <TabsList className="grid w-full grid-cols-2">
              <TabsTrigger value="login">Login</TabsTrigger>
              <TabsTrigger value="register">Register</TabsTrigger>
            </TabsList>
            
            <TabsContent value="login">
              <Card>
                <CardHeader>
                  <CardTitle>Login</CardTitle>
                  <CardDescription>Enter your credentials to access your account</CardDescription>
                </CardHeader>
                <CardContent>
                  <form onSubmit={handleLogin} className="space-y-4">
                    <div className="space-y-2">
                      <Label htmlFor="username">Username</Label>
                      <Input
                        id="username"
                        type="text"
                        value={loginForm.username}
                        onChange={(e) => setLoginForm({...loginForm, username: e.target.value})}
                        required
                      />
                    </div>
                    <div className="space-y-2">
                      <Label htmlFor="password">Password</Label>
                      <Input
                        id="password"
                        type="password"
                        value={loginForm.password}
                        onChange={(e) => setLoginForm({...loginForm, password: e.target.value})}
                        required
                      />
                    </div>
                    <Button type="submit" className="w-full">Login</Button>
                  </form>
                </CardContent>
              </Card>
            </TabsContent>
            
            <TabsContent value="register">
              <Card>
                <CardHeader>
                  <CardTitle>Register</CardTitle>
                  <CardDescription>Create a new account</CardDescription>
                </CardHeader>
                <CardContent>
                  <form onSubmit={handleRegister} className="space-y-4">
                    <div className="space-y-2">
                      <Label htmlFor="reg-username">Username</Label>
                      <Input
                        id="reg-username"
                        type="text"
                        value={registerForm.username}
                        onChange={(e) => setRegisterForm({...registerForm, username: e.target.value})}
                        required
                      />
                    </div>
                    <div className="space-y-2">
                      <Label htmlFor="email">Email</Label>
                      <Input
                        id="email"
                        type="email"
                        value={registerForm.email}
                        onChange={(e) => setRegisterForm({...registerForm, email: e.target.value})}
                        required
                      />
                    </div>
                    <div className="space-y-2">
                      <Label htmlFor="reg-password">Password</Label>
                      <Input
                        id="reg-password"
                        type="password"
                        value={registerForm.password}
                        onChange={(e) => setRegisterForm({...registerForm, password: e.target.value})}
                        required
                      />
                    </div>
                    <div className="space-y-2">
                      <Label htmlFor="role">Role</Label>
                      <Select value={registerForm.role} onValueChange={(value) => setRegisterForm({...registerForm, role: value})}>
                        <SelectTrigger>
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="user">User</SelectItem>
                          <SelectItem value="admin">Admin</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>
                    <Button type="submit" className="w-full">Register</Button>
                  </form>
                </CardContent>
              </Card>
            </TabsContent>
          </Tabs>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center h-16">
            <div className="flex items-center">
              <Package className="h-8 w-8 text-slate-800 mr-3" />
              <h1 className="text-xl font-semibold text-slate-900">Carton Manufacturing</h1>
            </div>
            <div className="flex items-center space-x-4">
              <span className="text-sm text-slate-600">Welcome, {user?.username}</span>
              <Badge variant={user?.role === 'admin' ? 'default' : 'secondary'}>
                {user?.role}
              </Badge>
              <Button variant="outline" onClick={handleLogout}>Logout</Button>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-6">
          <TabsList className="grid w-full grid-cols-4">
            <TabsTrigger value="orders" className="flex items-center gap-2">
              <FileText className="h-4 w-4" />
              Orders
            </TabsTrigger>
            <TabsTrigger value="buyers" className="flex items-center gap-2">
              <Users className="h-4 w-4" />
              Buyers
            </TabsTrigger>
            <TabsTrigger value="billing" className="flex items-center gap-2">
              <DollarSign className="h-4 w-4" />
              Billing
            </TabsTrigger>
            <TabsTrigger value="history" className="flex items-center gap-2">
              <Search className="h-4 w-4" />
              History
            </TabsTrigger>
          </TabsList>

          {/* Orders Tab */}
          <TabsContent value="orders">
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              {/* Order Form */}
              <div className="lg:col-span-2">
                <Card>
                  <CardHeader>
                    <CardTitle>Create New Order</CardTitle>
                    <CardDescription>Book a new order for box or pad manufacturing</CardDescription>
                  </CardHeader>
                  <CardContent>
                    <form onSubmit={handleCreateOrder} className="space-y-6">
                      <div className="grid grid-cols-2 gap-4">
                        <div className="space-y-2">
                          <Label>Order Type</Label>
                          <Select value={orderForm.type} onValueChange={(value) => {
                            setOrderForm({
                              ...orderForm, 
                              type: value,
                              dimensions: value === 'box' 
                                ? { length: 0, breadth: 0, height: 0 }
                                : { length: 0, breadth: 0 }
                            });
                          }}>
                            <SelectTrigger>
                              <SelectValue />
                            </SelectTrigger>
                            <SelectContent>
                              <SelectItem value="box">Box</SelectItem>
                              <SelectItem value="pad">Pad</SelectItem>
                            </SelectContent>
                          </Select>
                        </div>
                        <div className="space-y-2">
                          <Label>Buyer</Label>
                          <Select value={orderForm.buyer_id} onValueChange={(value) => setOrderForm({...orderForm, buyer_id: value})}>
                            <SelectTrigger>
                              <SelectValue placeholder="Select buyer" />
                            </SelectTrigger>
                            <SelectContent>
                              {buyers.map(buyer => (
                                <SelectItem key={buyer.id} value={buyer.id}>{buyer.name} - {buyer.company}</SelectItem>
                              ))}
                            </SelectContent>
                          </Select>
                        </div>
                      </div>

                      {/* Dates */}
                      <div className="grid grid-cols-2 gap-4">
                        <div className="space-y-2">
                          <Label>Order Date</Label>
                          <Popover>
                            <PopoverTrigger asChild>
                              <Button variant="outline" className="w-full justify-start text-left font-normal">
                                <CalendarIcon className="mr-2 h-4 w-4" />
                                {format(orderForm.order_date, "PPP")}
                              </Button>
                            </PopoverTrigger>
                            <PopoverContent className="w-auto p-0">
                              <Calendar
                                mode="single"
                                selected={orderForm.order_date}
                                onSelect={(date) => setOrderForm({...orderForm, order_date: date})}
                                initialFocus
                              />
                            </PopoverContent>
                          </Popover>
                        </div>
                        <div className="space-y-2">
                          <Label>Delivery Date</Label>
                          <Popover>
                            <PopoverTrigger asChild>
                              <Button variant="outline" className="w-full justify-start text-left font-normal">
                                <CalendarIcon className="mr-2 h-4 w-4" />
                                {format(orderForm.delivery_date, "PPP")}
                              </Button>
                            </PopoverTrigger>
                            <PopoverContent className="w-auto p-0">
                              <Calendar
                                mode="single"
                                selected={orderForm.delivery_date}
                                onSelect={(date) => setOrderForm({...orderForm, delivery_date: date})}
                                initialFocus
                              />
                            </PopoverContent>
                          </Popover>
                        </div>
                      </div>

                      {/* Dimensions */}
                      <div className="space-y-2">
                        <Label>Dimensions</Label>
                        <div className={`grid gap-4 ${orderForm.type === 'box' ? 'grid-cols-3' : 'grid-cols-2'}`}>
                          <div>
                            <Label className="text-xs">Length</Label>
                            <Input
                              type="number"
                              step="0.1"
                              value={orderForm.dimensions.length}
                              onChange={(e) => setOrderForm({
                                ...orderForm,
                                dimensions: {...orderForm.dimensions, length: parseFloat(e.target.value) || 0}
                              })}
                              required
                            />
                          </div>
                          <div>
                            <Label className="text-xs">Breadth</Label>
                            <Input
                              type="number"
                              step="0.1"
                              value={orderForm.dimensions.breadth}
                              onChange={(e) => setOrderForm({
                                ...orderForm,
                                dimensions: {...orderForm.dimensions, breadth: parseFloat(e.target.value) || 0}
                              })}
                              required
                            />
                          </div>
                          {orderForm.type === 'box' && (
                            <div>
                              <Label className="text-xs">Height</Label>
                              <Input
                                type="number"
                                step="0.1"
                                value={orderForm.dimensions.height}
                                onChange={(e) => setOrderForm({
                                  ...orderForm,
                                  dimensions: {...orderForm.dimensions, height: parseFloat(e.target.value) || 0}
                                })}
                                required
                              />
                            </div>
                          )}
                        </div>
                      </div>

                      {/* Ply */}
                      <div className="space-y-2">
                        <Label>Ply</Label>
                        <Select value={orderForm.ply.toString()} onValueChange={(value) => updatePlyFields(parseInt(value))}>
                          <SelectTrigger>
                            <SelectValue />
                          </SelectTrigger>
                          <SelectContent>
                            <SelectItem value="3">3 Ply</SelectItem>
                            <SelectItem value="5">5 Ply</SelectItem>
                          </SelectContent>
                        </Select>
                      </div>

                      {/* GSM Values */}
                      <div className="space-y-2">
                        <Label>GSM Values (per layer)</Label>
                        <div className="grid grid-cols-5 gap-2">
                          {orderForm.gsm_values.map((gsm, index) => (
                            <div key={index}>
                              <Label className="text-xs">Layer {index + 1}</Label>
                              <Input
                                type="number"
                                value={gsm}
                                onChange={(e) => {
                                  const newGsmValues = [...orderForm.gsm_values];
                                  newGsmValues[index] = parseInt(e.target.value) || 120;
                                  setOrderForm({...orderForm, gsm_values: newGsmValues});
                                }}
                                required
                              />
                            </div>
                          ))}
                        </div>
                      </div>

                      {/* Quality */}
                      <div className="space-y-2">
                        <Label>Quality (per layer)</Label>
                        <div className="grid grid-cols-5 gap-2">
                          {orderForm.quality.map((quality, index) => (
                            <div key={index}>
                              <Label className="text-xs">Layer {index + 1}</Label>
                              <Select value={quality} onValueChange={(value) => {
                                const newQuality = [...orderForm.quality];
                                newQuality[index] = value;
                                setOrderForm({...orderForm, quality: newQuality});
                              }}>
                                <SelectTrigger>
                                  <SelectValue />
                                </SelectTrigger>
                                <SelectContent>
                                  <SelectItem value="white">White</SelectItem>
                                  <SelectItem value="brown">Brown</SelectItem>
                                  <SelectItem value="custom">Custom</SelectItem>
                                </SelectContent>
                              </Select>
                            </div>
                          ))}
                        </div>
                      </div>

                      <div className="grid grid-cols-2 gap-4">
                        <div className="space-y-2">
                          <Label>Quantity</Label>
                          <Input
                            type="number"
                            value={orderForm.quantity}
                            onChange={(e) => setOrderForm({...orderForm, quantity: parseInt(e.target.value) || 1})}
                            required
                          />
                        </div>
                        <div className="space-y-2">
                          <Label>Print Type</Label>
                          <Select value={orderForm.print_type} onValueChange={(value) => setOrderForm({...orderForm, print_type: value})}>
                            <SelectTrigger>
                              <SelectValue />
                            </SelectTrigger>
                            <SelectContent>
                              <SelectItem value="none">None</SelectItem>
                              <SelectItem value="1-side">1 Side</SelectItem>
                              <SelectItem value="2-side">2 Side</SelectItem>
                              <SelectItem value="4-side">4 Side</SelectItem>
                            </SelectContent>
                          </Select>
                        </div>
                      </div>

                      {/* Add-ons */}
                      <div className="space-y-2">
                        <Label>Add-ons</Label>
                        <div className="flex flex-wrap gap-4">
                          {['pin', 'patti', 'handle', 'partition'].map((addon) => (
                            <div key={addon} className="flex items-center space-x-2">
                              <Checkbox
                                id={addon}
                                checked={orderForm.addons.includes(addon)}
                                onCheckedChange={(checked) => {
                                  if (checked) {
                                    setOrderForm({...orderForm, addons: [...orderForm.addons, addon]});
                                  } else {
                                    setOrderForm({...orderForm, addons: orderForm.addons.filter(a => a !== addon)});
                                  }
                                }}
                              />
                              <Label htmlFor={addon} className="capitalize">{addon}</Label>
                            </div>
                          ))}
                        </div>
                      </div>

                      <div className="grid grid-cols-2 gap-4">
                        <div className="space-y-2">
                          <Label>Wastage %</Label>
                          <Input
                            type="number"
                            step="0.1"
                            value={orderForm.wastage_percent}
                            onChange={(e) => setOrderForm({...orderForm, wastage_percent: parseFloat(e.target.value) || 0})}
                          />
                        </div>
                        <div className="space-y-2">
                          <Label>Rate per unit</Label>
                          <div className="flex gap-2">
                            <Input
                              type="number"
                              step="0.01"
                              value={orderForm.rate || ''}
                              onChange={(e) => setOrderForm({...orderForm, rate: parseFloat(e.target.value) || null})}
                              placeholder="Auto-calculated"
                            />
                            <Button type="button" variant="outline" onClick={calculateRate}>
                              Calculate
                            </Button>
                          </div>
                        </div>
                      </div>

                      <div className="space-y-2">
                        <Label>Remarks</Label>
                        <Textarea
                          value={orderForm.remarks}
                          onChange={(e) => setOrderForm({...orderForm, remarks: e.target.value})}
                          placeholder="Any additional notes..."
                        />
                      </div>

                      <Button type="submit" className="w-full">Create Order</Button>
                    </form>
                  </CardContent>
                </Card>
              </div>

              {/* Recent Orders */}
              <div>
                <Card>
                  <CardHeader>
                    <CardTitle>Recent Orders</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <div className="space-y-4">
                      {orders.slice(0, 5).map((order) => (
                        <div key={order.id} className="border rounded-lg p-3">
                          <div className="flex justify-between items-start mb-2">
                            <div>
                              <Badge variant="outline">#{order.order_no}</Badge>
                              <p className="text-sm font-medium">{order.buyer_name}</p>
                            </div>
                            <Badge className={order.is_billed ? 'bg-green-100 text-green-800' : 'bg-yellow-100 text-yellow-800'}>
                              {order.is_billed ? 'Billed' : 'Pending'}
                            </Badge>
                          </div>
                          <p className="text-xs text-slate-600">
                            {order.type.toUpperCase()} • {order.quantity} units • ₹{order.rate * order.quantity}
                          </p>
                          <div className="flex gap-2 mt-2">
                            <Button size="sm" variant="outline" onClick={() => downloadProductionOrderPDF(order.id)}>
                              <Download className="h-4 w-4" />
                            </Button>
                          </div>
                        </div>
                      ))}
                    </div>
                  </CardContent>
                </Card>
              </div>
            </div>
          </TabsContent>

          {/* Buyers Tab */}
          <TabsContent value="buyers">
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <Card>
                <CardHeader>
                  <CardTitle>Add New Buyer</CardTitle>
                </CardHeader>
                <CardContent>
                  <form onSubmit={handleCreateBuyer} className="space-y-4">
                    <div className="space-y-2">
                      <Label>Name</Label>
                      <Input
                        value={buyerForm.name}
                        onChange={(e) => setBuyerForm({...buyerForm, name: e.target.value})}
                        required
                      />
                    </div>
                    <div className="space-y-2">
                      <Label>Company</Label>
                      <Input
                        value={buyerForm.company}
                        onChange={(e) => setBuyerForm({...buyerForm, company: e.target.value})}
                        required
                      />
                    </div>
                    <div className="space-y-2">
                      <Label>Phone</Label>
                      <Input
                        value={buyerForm.phone}
                        onChange={(e) => setBuyerForm({...buyerForm, phone: e.target.value})}
                        required
                      />
                    </div>
                    <div className="space-y-2">
                      <Label>Address</Label>
                      <Textarea
                        value={buyerForm.address}
                        onChange={(e) => setBuyerForm({...buyerForm, address: e.target.value})}
                        required
                      />
                    </div>
                    <div className="space-y-2">
                      <Label>GST (Optional)</Label>
                      <Input
                        value={buyerForm.gst}
                        onChange={(e) => setBuyerForm({...buyerForm, gst: e.target.value})}
                      />
                    </div>
                    <Button type="submit" className="w-full">Add Buyer</Button>
                  </form>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle>Buyers List</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4 max-h-96 overflow-y-auto">
                    {buyers.map((buyer) => (
                      <div key={buyer.id} className="border rounded-lg p-3">
                        <h4 className="font-medium">{buyer.name}</h4>
                        <p className="text-sm text-slate-600">{buyer.company}</p>
                        <p className="text-sm text-slate-600">{buyer.phone}</p>
                        {buyer.gst && <Badge variant="outline" className="mt-1">GST: {buyer.gst}</Badge>}
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            </div>
          </TabsContent>

          {/* Billing Tab */}
          <TabsContent value="billing">
            <Card>
              <CardHeader>
                <CardTitle>Billing Management</CardTitle>
                <CardDescription>Create bills for completed orders</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <h3 className="text-lg font-medium">Unbilled Orders</h3>
                  {orders.filter(order => !order.is_billed).map((order) => (
                    <div key={order.id} className="border rounded-lg p-4">
                      <div className="flex justify-between items-start mb-4">
                        <div>
                          <Badge variant="outline">Order #{order.order_no}</Badge>
                          <h4 className="font-medium mt-1">{order.buyer_name}</h4>
                          <p className="text-sm text-slate-600">
                            {order.type.toUpperCase()} • {order.quantity} units • ₹{order.rate} each
                          </p>
                        </div>
                        <div className="text-right">
                          <p className="text-lg font-bold">₹{order.rate * order.quantity}</p>
                          <p className="text-sm text-slate-600">Total Amount</p>
                        </div>
                      </div>
                      <div className="grid grid-cols-3 gap-4">
                        <div>
                          <Label>Tax %</Label>
                          <Input type="number" defaultValue="0" step="0.1" />
                        </div>
                        <div>
                          <Label>Discount</Label>
                          <Input type="number" defaultValue="0" step="0.01" />
                        </div>
                        <div>
                          <Label>Transport</Label>
                          <Input type="number" defaultValue="0" step="0.01" />
                        </div>
                      </div>
                      <Button className="mt-4">Generate Bill</Button>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          {/* History Tab */}
          <TabsContent value="history">
            <Card>
              <CardHeader>
                <CardTitle>Order History</CardTitle>
                <CardDescription>View and filter all orders</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {/* Filters */}
                  <div className="flex gap-4">
                    <Select>
                      <SelectTrigger className="w-48">
                        <SelectValue placeholder="Filter by buyer" />
                      </SelectTrigger>
                      <SelectContent>
                        {buyers.map(buyer => (
                          <SelectItem key={buyer.id} value={buyer.id}>{buyer.name}</SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                    <Select>
                      <SelectTrigger className="w-32">
                        <SelectValue placeholder="Ply" />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="3">3 Ply</SelectItem>
                        <SelectItem value="5">5 Ply</SelectItem>
                      </SelectContent>
                    </Select>
                    <Select>
                      <SelectTrigger className="w-40">
                        <SelectValue placeholder="Print type" />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="none">None</SelectItem>
                        <SelectItem value="1-side">1 Side</SelectItem>
                        <SelectItem value="2-side">2 Side</SelectItem>
                        <SelectItem value="4-side">4 Side</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>

                  {/* Orders Table */}
                  <div className="border rounded-lg">
                    <Table>
                      <TableHeader>
                        <TableRow>
                          <TableHead>Order #</TableHead>
                          <TableHead>Buyer</TableHead>
                          <TableHead>Type</TableHead>
                          <TableHead>Dimensions</TableHead>
                          <TableHead>Ply</TableHead>
                          <TableHead>Quantity</TableHead>
                          <TableHead>Rate</TableHead>
                          <TableHead>Total</TableHead>
                          <TableHead>Status</TableHead>
                          <TableHead>Actions</TableHead>
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {orders.map((order) => {
                          const dimensions = order.type === 'box' 
                            ? `${order.dimensions.length}×${order.dimensions.breadth}×${order.dimensions.height}`
                            : `${order.dimensions.length}×${order.dimensions.breadth}`;
                          
                          return (
                            <TableRow key={order.id}>
                              <TableCell>#{order.order_no}</TableCell>
                              <TableCell>{order.buyer_name}</TableCell>
                              <TableCell className="uppercase">{order.type}</TableCell>
                              <TableCell>{dimensions}</TableCell>
                              <TableCell>{order.ply}</TableCell>
                              <TableCell>{order.quantity}</TableCell>
                              <TableCell>₹{order.rate}</TableCell>
                              <TableCell>₹{order.rate * order.quantity}</TableCell>
                              <TableCell>
                                <Badge className={order.is_billed ? 'bg-green-100 text-green-800' : 'bg-yellow-100 text-yellow-800'}>
                                  {order.is_billed ? 'Billed' : 'Pending'}
                                </Badge>
                              </TableCell>
                              <TableCell>
                                <Button size="sm" variant="outline" onClick={() => downloadProductionOrderPDF(order.id)}>
                                  <Download className="h-4 w-4" />
                                </Button>
                              </TableCell>
                            </TableRow>
                          );
                        })}
                      </TableBody>
                    </Table>
                  </div>
                </div>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
}

export default App;