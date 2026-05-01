const API_URL = 'http://localhost:8000/expenses';

// DOM Elements
const form = document.getElementById('expense-form');
const amountInput = document.getElementById('amount');
const categoryInput = document.getElementById('category');
const dateInput = document.getElementById('date');
const descriptionInput = document.getElementById('description');
const submitBtn = document.getElementById('submit-btn');
const btnText = submitBtn.querySelector('.btn-text');
const btnSpinner = submitBtn.querySelector('.spinner');
const formMessage = document.getElementById('form-message');

const filterCategory = document.getElementById('filter-category');
const sortDate = document.getElementById('sort-date');
const expensesList = document.getElementById('expenses-list');
const totalAmountEl = document.getElementById('total-amount');

const loadingState = document.getElementById('loading-state');
const errorState = document.getElementById('error-state');
const emptyState = document.getElementById('empty-state');
const retryBtn = document.getElementById('retry-btn');

// State
let expenses = [];
let isSubmitting = false;

// Format Currency
const formatCurrency = (amount) => {
    return new Intl.NumberFormat('en-IN', {
        style: 'currency',
        currency: 'INR'
    }).format(amount);
};

// Format Date
const formatDate = (dateStr) => {
    const options = { year: 'numeric', month: 'short', day: 'numeric' };
    return new Date(dateStr).toLocaleDateString(undefined, options);
};

// Generate Idempotency Key
const generateIdempotencyKey = () => {
    return crypto.randomUUID ? crypto.randomUUID() : Math.random().toString(36).substring(2) + Date.now().toString(36);
};

// Fetch Expenses
const fetchExpenses = async () => {
    showState('loading');
    
    try {
        const category = filterCategory.value;
        const sort = sortDate.value;
        
        let url = new URL(API_URL);
        if (category) url.searchParams.append('category', category);
        if (sort) url.searchParams.append('sort', sort);

        const response = await fetch(url.toString());
        if (!response.ok) throw new Error('Failed to fetch');
        
        expenses = await response.json();
        
        renderExpenses();
    } catch (error) {
        console.error('Fetch error:', error);
        showState('error');
    }
};

// Render Expenses
const renderExpenses = () => {
    expensesList.innerHTML = '';
    
    if (expenses.length === 0) {
        showState('empty');
        updateTotal(0);
        return;
    }
    
    showState('list');
    
    let total = 0;
    const categoryTotals = {};
    
    expenses.forEach((expense, index) => {
        total += expense.amount;
        
        if (!categoryTotals[expense.category]) {
            categoryTotals[expense.category] = 0;
        }
        categoryTotals[expense.category] += expense.amount;
        
        const li = document.createElement('li');
        li.className = 'expense-item';
        li.style.animationDelay = `${index * 0.05}s`;
        
        li.innerHTML = `
            <div class="expense-info">
                <div class="expense-header">
                    <span class="expense-category">${expense.category}</span>
                    <span class="expense-desc">${expense.description || 'No description'}</span>
                </div>
                <div class="expense-date">${formatDate(expense.date)}</div>
            </div>
            <div class="expense-amount">${formatCurrency(expense.amount)}</div>
        `;
        
        expensesList.appendChild(li);
    });
    
    updateTotal(total);
    updateSummaryBreakdown(categoryTotals);
};

// Update Total Amount
const updateTotal = (total) => {
    totalAmountEl.textContent = formatCurrency(total);
};

// Update Summary Breakdown
const updateSummaryBreakdown = (categoryTotals) => {
    const breakdownEl = document.getElementById('summary-breakdown');
    breakdownEl.innerHTML = '';
    
    const categories = Object.keys(categoryTotals).sort((a, b) => categoryTotals[b] - categoryTotals[a]);
    
    if (categories.length <= 1) {
        // Hide breakdown if only one category is visible
        breakdownEl.style.display = 'none';
        return;
    }
    
    breakdownEl.style.display = 'flex';
    
    categories.forEach(category => {
        const pill = document.createElement('div');
        pill.className = 'summary-category-pill';
        pill.innerHTML = `
            <span class="summary-category-name">${category}</span>
            <span class="summary-category-total">${formatCurrency(categoryTotals[category])}</span>
        `;
        breakdownEl.appendChild(pill);
    });
};

// Show Specific State
const showState = (state) => {
    loadingState.classList.add('hidden');
    errorState.classList.add('hidden');
    emptyState.classList.add('hidden');
    expensesList.classList.remove('hidden');
    
    if (state === 'loading') {
        loadingState.classList.remove('hidden');
        expensesList.classList.add('hidden');
    } else if (state === 'error') {
        errorState.classList.remove('hidden');
        expensesList.classList.add('hidden');
    } else if (state === 'empty') {
        emptyState.classList.remove('hidden');
    }
};

// Set Form Submitting State
const setSubmitting = (submitting) => {
    isSubmitting = submitting;
    submitBtn.disabled = submitting;
    
    if (submitting) {
        btnText.classList.add('hidden');
        btnSpinner.classList.remove('hidden');
    } else {
        btnText.classList.remove('hidden');
        btnSpinner.classList.add('hidden');
    }
};

// Show Form Message
const showMessage = (msg, type) => {
    formMessage.textContent = msg;
    formMessage.className = `form-message msg-${type}`;
    
    setTimeout(() => {
        formMessage.textContent = '';
    }, 4000);
};

// Handle Form Submit
form.addEventListener('submit', async (e) => {
    e.preventDefault();
    if (isSubmitting) return;
    
    const amount = parseFloat(amountInput.value);
    if (isNaN(amount) || amount <= 0) {
        showMessage('Amount must be greater than 0', 'error');
        return;
    }
    
    const newExpense = {
        amount,
        category: categoryInput.value,
        date: dateInput.value,
        description: descriptionInput.value,
        idempotency_key: generateIdempotencyKey()
    };
    
    setSubmitting(true);
    
    try {
        const response = await fetch(API_URL, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(newExpense)
        });
        
        if (!response.ok) throw new Error('Failed to add expense');
        
        showMessage('Expense added successfully!', 'success');
        form.reset();
        
        // Default to today's date
        dateInput.valueAsDate = new Date();
        
        // Refresh list
        await fetchExpenses();
        
    } catch (error) {
        console.error('Submit error:', error);
        showMessage('Failed to add expense. Please try again.', 'error');
    } finally {
        setSubmitting(false);
    }
});

// Event Listeners
filterCategory.addEventListener('change', fetchExpenses);
sortDate.addEventListener('change', fetchExpenses);
retryBtn.addEventListener('click', fetchExpenses);

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    dateInput.valueAsDate = new Date(); // Set default date to today
    fetchExpenses();
});
