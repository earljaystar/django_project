document.addEventListener('DOMContentLoaded', function() {
    // Form validation for transfer forms
    const transferForms = document.querySelectorAll('form');

    transferForms.forEach(form => {
        form.addEventListener('submit', function(e) {
            const amountInput = form.querySelector('input[name="amount"]');
            if (amountInput) {
                const amount = parseFloat(amountInput.value);
                if (isNaN(amount) || amount <= 0) {
                    e.preventDefault();
                    alert('Please enter a valid amount greater than zero');
                }
            }
        });
    });

    // Account selection handler
    const fromAccountSelects = document.querySelectorAll('select[name="from_account"]');
    fromAccountSelects.forEach(select => {
        select.addEventListener('change', function() {
            const accountId = this.value;
            // You could add logic here to update the balance display
            console.log('Selected account:', accountId);
        });
    });

    // Toast notification handler
    const messages = document.querySelector('.messages');
    if (messages) {
        setTimeout(() => {
            messages.style.opacity = '0';
            setTimeout(() => {
                messages.style.display = 'none';
            }, 500);
        }, 5000);
    }
});