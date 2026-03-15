// ============================================================
//  ShopFlow — Shared Database (localStorage)
//  All pages import this script for consistent data access
// ============================================================

var DEFAULT_PRODUCTS = [
  { id:'P001', name:'Basmati Rice 1kg',   price:120, stock:45, category:'Grocery',       emoji:'🌾', sold:0 },
  { id:'P002', name:'Tata Tea 250g',      price:95,  stock:30, category:'Beverages',     emoji:'🍵', sold:0 },
  { id:'P003', name:'Amul Butter 500g',   price:280, stock:12, category:'Dairy',         emoji:'🧈', sold:0 },
  { id:'P004', name:"Lay's Chips",        price:30,  stock:60, category:'Snacks',        emoji:'🍟', sold:0 },
  { id:'P005', name:'Colgate Paste',      price:85,  stock:25, category:'Personal Care', emoji:'🦷', sold:0 },
  { id:'P006', name:'Maggi Noodles',      price:14,  stock:80, category:'Snacks',        emoji:'🍜', sold:0 },
  { id:'P007', name:'Sunflower Oil 1L',   price:160, stock:3,  category:'Grocery',       emoji:'🫙', sold:0 },
  { id:'P008', name:'Horlicks 500g',      price:320, stock:8,  category:'Beverages',     emoji:'🥛', sold:0 },
  { id:'P009', name:'Aashirvaad Atta 5kg',price:250, stock:20, category:'Grocery',       emoji:'🌽', sold:0 },
  { id:'P010', name:'Kissan Jam 500g',    price:110, stock:18, category:'Snacks',        emoji:'🍓', sold:0 },
];

var DB = {
  load: function() {
    return {
      products:  JSON.parse(localStorage.getItem('sf_products')  || JSON.stringify(DEFAULT_PRODUCTS)),
      customers: JSON.parse(localStorage.getItem('sf_customers') || '[]'),
      sales:     JSON.parse(localStorage.getItem('sf_sales')     || '[]'),
      bill:      parseInt(localStorage.getItem('sf_bill')        || '1001')
    };
  },
  save: function(data) {
    localStorage.setItem('sf_products',  JSON.stringify(data.products));
    localStorage.setItem('sf_customers', JSON.stringify(data.customers));
    localStorage.setItem('sf_sales',     JSON.stringify(data.sales));
    localStorage.setItem('sf_bill',      data.bill);
  },
  getProducts:  function() { return this.load().products;  },
  getCustomers: function() { return this.load().customers; },
  getSales:     function() { return this.load().sales;     },
  getProduct:   function(id) { return this.getProducts().find(function(p){ return p.id === id; }); },
  getCustomer:  function(phone) { return this.getCustomers().find(function(c){ return c.phone === phone; }); }
};
