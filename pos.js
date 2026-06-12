$(document).ready(function() {
    let billItems = [];
    const TAX_RATE = 0.18;

    // --- Search & Selection ---
    const searchInput = $('#productSearch');
    const resultsDiv = $('#searchResults');
    const barcodeInput = $('#barcodeScanner');

    searchInput.on('input', function() {
        const query = $(this).val();
        if (query.length < 2) {
            resultsDiv.addClass('d-none');
            return;
        }

        $.get('/api/search_product', { query: query }, function(data) {
            resultsDiv.empty().removeClass('d-none');
            if (data.products.length === 0) {
                resultsDiv.append('<div class="list-group-item">No products found</div>');
            } else {
                data.products.forEach(product => {
                    const item = $(`
                        <a href="#" class="list-group-item list-group-item-action d-flex justify-content-between align-items-center">
                            <div>
                                <strong>${product.product_name}</strong><br>
                                <small class="text-muted">${product.barcode || 'No Barcode'} | Stock: ${product.stock_quantity}</small>
                            </div>
                            <span class="badge bg-primary">₹${product.selling_price}</span>
                        </a>
                    `);
                    item.on('click', function(e) {
                        e.preventDefault();
                        addToBill(product);
                        searchInput.val('');
                        resultsDiv.addClass('d-none');
                    });
                    resultsDiv.append(item);
                });
            }
        });
    });

    // Close search on click outside
    $(document).on('click', function(e) {
        if (!$(e.target).closest('#productSearch, #searchResults').length) {
            resultsDiv.addClass('d-none');
        }
    });

    // --- Barcode Scanning ---
    barcodeInput.on('keypress', function(e) {
        if (e.which === 13) { // Enter key
            const barcode = $(this).val();
            if (barcode) {
                $.get('/api/search_product', { query: barcode }, function(data) {
                    if (data.products.length > 0) {
                        addToBill(data.products[0]);
                        barcodeInput.val('').focus();
                    } else {
                        alert("Product not found for this barcode!");
                        barcodeInput.val('').focus();
                    }
                });
            }
        }
    });

    // Keep barcode focused for fast scanning
    $(document).on('keydown', function(e) {
        if (e.key === 'F2') {
            e.preventDefault();
            searchInput.focus();
        }
        if (e.key === 'F8') {
            e.preventDefault();
            $('#generateBillBtn').click();
        }
    });

    // --- Bill Management ---
    function addToBill(product) {
        const existingItem = billItems.find(item => item.id === product.id);
        if (existingItem) {
            if (existingItem.quantity >= existingItem.stock) {
                alert(`Only ${existingItem.stock} units available in stock.`);
                return;
            }
            existingItem.quantity += 1;
            existingItem.subtotal = existingItem.quantity * existingItem.price;
        } else {
            billItems.push({
                id: product.id,
                name: product.product_name,
                price: parseFloat(product.selling_price),
                stock: parseInt(product.stock_quantity, 10) || 0,
                quantity: 1,
                subtotal: parseFloat(product.selling_price)
            });
        }
        renderBill();
    }

    function renderBill() {
        const tbody = $('#billBody');
        tbody.empty();
        
        let subtotal = 0;

        billItems.forEach((item, index) => {
            subtotal += item.subtotal;
            const row = $(`
                <tr>
                    <td class="px-3">
                        <h6 class="mb-0 text-dark">${item.name}</h6>
                    </td>
                    <td>₹${item.price.toFixed(2)}</td>
                    <td style="width: 150px;">
                        <div class="input-group input-group-sm">
                            <button class="btn btn-outline-secondary minus-qty" data-index="${index}">-</button>
                            <input type="number" class="form-control text-center qty-input" value="${item.quantity}" data-index="${index}">
                            <button class="btn btn-outline-secondary plus-qty" data-index="${index}">+</button>
                        </div>
                    </td>
                    <td>₹${item.subtotal.toFixed(2)}</td>
                    <td class="text-end px-3">
                        <button class="btn btn-sm btn-link text-danger remove-item" data-index="${index}">
                            <i class="fas fa-trash"></i>
                        </button>
                    </td>
                </tr>
            `);
            tbody.append(row);
        });

        calculateTotals(subtotal);
    }

    function calculateTotals(subtotal) {
        const tax = subtotal * TAX_RATE;
        const total = subtotal + tax;

        $('#displaySubtotal').text(`₹${subtotal.toFixed(2)}`);
        $('#displayTax').text(`₹${tax.toFixed(2)}`);
        $('#displayTotal').text(`₹${total.toFixed(2)}`);
    }

    // --- Event Listeners for Bill Table ---
    $(document).on('click', '.plus-qty', function() {
        const index = $(this).data('index');
        if (billItems[index].quantity >= billItems[index].stock) {
            alert(`Only ${billItems[index].stock} units available in stock.`);
            return;
        }
        billItems[index].quantity += 1;
        billItems[index].subtotal = billItems[index].quantity * billItems[index].price;
        renderBill();
    });

    $(document).on('click', '.minus-qty', function() {
        const index = $(this).data('index');
        if (billItems[index].quantity > 1) {
            billItems[index].quantity -= 1;
            billItems[index].subtotal = billItems[index].quantity * billItems[index].price;
        } else {
            billItems.splice(index, 1);
        }
        renderBill();
    });

    $(document).on('click', '.remove-item', function() {
        const index = $(this).data('index');
        billItems.splice(index, 1);
        renderBill();
    });

    $(document).on('change', '.qty-input', function() {
        const index = $(this).data('index');
        const qty = parseInt($(this).val());
        if (qty > 0) {
            if (qty > billItems[index].stock) {
                alert(`Only ${billItems[index].stock} units available in stock.`);
                $(this).val(billItems[index].quantity);
                return;
            }
            billItems[index].quantity = qty;
            billItems[index].subtotal = billItems[index].quantity * billItems[index].price;
            renderBill();
        } else {
            billItems.splice(index, 1);
            renderBill();
        }
    });

    $('#clearBillBtn').on('click', function() {
        if (confirm("Clear current bill?")) {
            billItems = [];
            renderBill();
        }
    });

    // --- Generate Bill API ---
    $('#generateBillBtn').on('click', function() {
        if (billItems.length === 0) {
            alert("No items added to bill");
            return;
        }

        const subtotal = billItems.reduce((sum, item) => sum + item.subtotal, 0);
        const tax = subtotal * TAX_RATE;
        const netTotal = subtotal + tax;

        const data = {
            items: billItems,
            total: subtotal,
            tax: tax,
            net_total: netTotal,
            customer: $('#customerName').val()
        };

        $.ajax({
            url: '/api/generate_bill',
            type: 'POST',
            contentType: 'application/json',
            data: JSON.stringify(data),
            success: function(response) {
                if (response.success) {
                    $('#savedBillNo').text(response.bill_no);
                    $('#billSuccessModal').modal('show');
                    
                    // Save bill data for PDF
                    window.lastBillData = {
                        bill_no: response.bill_no,
                        items: billItems,
                        total: subtotal,
                        tax: tax,
                        net_total: netTotal,
                        customer: $('#customerName').val(),
                        date: new Date().toLocaleString()
                    };

                    // Reset
                    billItems = [];
                    renderBill();
                    $('#customerName').val('');
                } else {
                    alert(response.message || "Unable to generate bill.");
                }
            },
            error: function(xhr) {
                const msg = (xhr.responseJSON && xhr.responseJSON.message) || "Unable to generate bill.";
                alert(msg);
            }
        });
    });

    // --- PDF Generation ---
    $('#downloadPdfBtn').on('click', function() {
        generatePDF(window.lastBillData);
    });

    function generatePDF(data) {
        const { jsPDF } = window.jspdf;
        const doc = new jsPDF();
        
        const shop = window.shopDetails || { name: 'Shop', phone: '', address: '', gst: '' };

        // Header - Shop Details
        doc.setFontSize(22);
        doc.setFont(undefined, 'bold');
        doc.text(shop.name.toUpperCase(), 105, 20, { align: 'center' });
        
        doc.setFontSize(10);
        doc.setFont(undefined, 'normal');
        doc.text(shop.address, 105, 28, { align: 'center' });
        doc.text(`Phone: ${shop.phone}`, 105, 33, { align: 'center' });
        if (shop.gst) doc.text(`GSTIN: ${shop.gst}`, 105, 38, { align: 'center' });

        doc.setLineWidth(0.5);
        doc.line(20, 42, 190, 42);

        // Bill Info
        doc.setFontSize(11);
        doc.text(`Bill No: ${data.bill_no}`, 20, 50);
        doc.text(`Date  : ${data.date}`, 20, 56);
        if (data.customer) doc.text(`Customer: ${data.customer}`, 20, 62);

        const tableData = data.items.map(item => [
            item.name,
            `₹${item.price.toFixed(2)}`,
            item.quantity,
            `₹${item.subtotal.toFixed(2)}`
        ]);

        doc.autoTable({
            head: [['Description', 'Price', 'Qty', 'Amount']],
            body: tableData,
            startY: 68,
            theme: 'striped',
            headStyles: { fillColor: [40, 40, 40] },
            styles: { fontSize: 9 }
        });

        const finalY = doc.lastAutoTable.finalY + 10;
        doc.setFontSize(10);
        doc.text(`Subtotal:`, 140, finalY);
        doc.text(`₹${data.total.toFixed(2)}`, 190, finalY, { align: 'right' });
        
        doc.text(`Tax (GST 18%):`, 140, finalY + 7);
        doc.text(`₹${data.tax.toFixed(2)}`, 190, finalY + 7, { align: 'right' });
        
        doc.setFontSize(13);
        doc.setFont(undefined, 'bold');
        doc.text(`GRAND TOTAL:`, 140, finalY + 15);
        doc.text(`₹${data.net_total.toFixed(2)}`, 190, finalY + 15, { align: 'right' });

        doc.setFontSize(10);
        doc.setFont(undefined, 'italic');
        doc.text("Thank you for shopping with us!", 105, finalY + 30, { align: 'center' });
        doc.text("Visit Again!", 105, finalY + 35, { align: 'center' });

        doc.save(`${data.bill_no}.pdf`);
    }
});
