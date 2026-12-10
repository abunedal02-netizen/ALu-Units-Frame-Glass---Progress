import json

# 1. UPDATE FORM.HTML
html_code = """<!DOCTYPE html>
<html>
<head>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>ALu-Units / Frame & Glass - Progress</title>
    <link rel="manifest" href="/manifest.json">
    <style>
        /* COLD GREY & COLD BLUE THEME */
        body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; max-width: 600px; margin: 20px auto; padding: 0 12px; background-color: #f4f6f8; color: #333; }
        h2 { color: #2b3a4a; text-align: center; }
        label { display: block; margin-top: 12px; font-weight: 600; font-size: 14px; color: #4a5a6a;}
        input, select, textarea { width: 100%; padding: 10px; font-size: 14px; margin-top: 4px; box-sizing: border-box; border: 1px solid #b0c0d0; border-radius: 4px; background-color: #ffffff; color: #333;}
        select { font-weight: 500; }
        select:disabled { background-color: #e2e6ea; color: #8a9ba8; cursor: not-allowed; }
        .readonly-box { background-color: #eef1f4; border: 1px solid #d0d8e0; padding: 10px; border-radius: 4px; margin-top: 4px; font-size: 13px; color: #5a6b7a; word-wrap: break-word;}

        /* BUTTONS */
        button { margin-top: 15px; width: 100%; padding: 12px; font-size: 16px; background: #3b536b; color: white; border: none; border-radius: 6px; cursor: pointer; font-weight: bold; transition: background 0.3s;}
        button:hover { background: #2b3a4a; }
        .hidden { display: none; }
        hr { margin: 20px 0; border: 0; border-top: 1px solid #d0d8e0; }
        .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
        .cart-box { border: 2px solid #3b536b; padding: 10px; margin-top: 20px; border-radius: 6px; background-color: #eef1f4;}
        .cart-item { border-bottom: 1px solid #d0d8e0; padding: 8px 0; font-size: 14px; word-wrap: break-word; display: flex; justify-content: space-between; align-items: center; }

        /* SPECIFIC BUTTONS */
        .btn-remove { background: #d9534f; color: white; border: none; border-radius: 4px; padding: 5px 10px; font-size: 14px; cursor: pointer; width: auto; margin-top: 0;}
        .btn-remove:hover { background: #c9302c; }
        .btn-add { background: #5cb85c; }
        .btn-add:hover { background: #4cae4c; }
        .btn-submit { background: #2b3a4a; margin-top: 20px; font-size: 18px;}
        .btn-submit:hover { background: #1a2530; }

        option:disabled { color: #ccc; background-color: #f5f5f5; font-style: italic; }

        /* VIEW BUTTONS */
        .view-btn { display: block; text-align: center; padding: 12px; color: white; text-decoration: none; border-radius: 6px; font-weight: bold; margin-top: 10px; transition: opacity 0.3s;}
        .view-btn:hover { opacity: 0.9; }
        .btn-iso { background: #5a7a9a; } /* Cold Blue */
        .btn-table { background: #e09f3e; } /* Gold/Orange */
        .btn-floor { background: #3b536b; } /* Dark Grey/Blue */

        /* SYNC BUTTON */
        .btn-sync { background: #3b536b; margin-bottom: 20px; display: flex; justify-content: center; align-items: center; gap: 10px; }
        .btn-sync.has-data { background: #d9534f; animation: pulse 2s infinite; }
        @keyframes pulse { 0% { opacity: 1; } 50% { opacity: 0.7; } 100% { opacity: 1; } }

        /* TOAST */
        #toast { visibility: hidden; min-width: 250px; margin-left: -125px; background-color: #2b3a4a; color: #fff; text-align: center; border-radius: 4px; padding: 16px; position: fixed; z-index: 1; left: 50%; bottom: 30px; font-size: 16px; opacity: 0; transition: opacity 0.5s, bottom 0.5s; }
        #toast.show { visibility: visible; opacity: 1; bottom: 50px; }

        /* DONE SELECT */
        select.done-select { background-color: #d4edda; color: #155724; font-weight: bold; border-color: #c3e6cb; opacity: 1; }
    </style>
</head>
<body>
    <div id="toast"></div>
    <h2>ALu-Units / Frame & Glass - Progress</h2>

    <button id="downloadOfflineBtn" onclick="downloadOfflineData()">📥 Download Data for Offline Use</button>
    <p id="downloadStatus" style="color: #5cb85c; font-weight: bold; display: none; text-align: center; margin-top: 15px;">✅ Data is up to date!</p>

    <button id="syncBtn" class="btn-sync hidden" onclick="syncPendingData()">🔄 Sync Pending Data <span id="syncCount" style="background: white; color: #d9534f; padding: 2px 8px; border-radius: 10px; font-size: 12px;">0</span></button>

    <label>Team Leader Name</label>
    <input type="text" id="team_leader" required placeholder="Enter your name">

    <label>1. Zone</label>
    <select id="zone" required onchange="loadVillaTypes()"><option value="">Select Zone</option><option value="1">Zone 1</option><option value="2">Zone 2</option><option value="3">Zone 3</option><option value="4">Zone 4</option><option value="5">Zone 5</option></select>

    <label>2. Villa Type</label>
    <select id="villa_type" required onchange="onVillaTypeChange()" disabled><option value="">Select Type</option></select>

    <div id="isometric_container" class="hidden"></div>
    <div id="villa_type_tables_container" class="hidden"></div>

    <div class="grid-2" style="margin-top: 15px;">
        <div><label>3. Villa No</label><select id="villa_no" required onchange="loadLevels()" disabled><option value="">Select Villa</option></select></div>
        <div><label>4. Level</label><select id="level" required onchange="loadCodes()" disabled><option value="">Select Level</option></select></div>
    </div>

    <div id="floor_plan_container" class="hidden" style="margin-top: 15px;">
        <a id="floor_plan_link" href="#" class="view-btn btn-floor">📐 Open Floor Plan</a>
    </div>

    <label>5. CW Code</label>
    <select id="cw_code" required onchange="loadDetails()" disabled><option value="">Select CW Code</option></select>

    <div id="details_section" class="hidden">
        <hr>
        <label>Description / Item</label>
        <div id="desc_box" class="readonly-box"></div>
        <input type="hidden" id="description">
        <div id="image_container" class="hidden" style="text-align: center; margin-top: 10px;">
            <a id="cw_image_link" href="#" onclick="openImageFromDB(event, this.getAttribute('data-url'))"><img id="cw_image" src="" alt="Tap to enlarge" style="max-width: 100%; max-height: 200px; border-radius: 6px; border: 1px solid #b0c0d0; cursor: pointer;"></a>
            <p style="font-size: 12px; color: #3b536b; margin-top: 5px;">👆 Tap image to zoom in</p>
        </div>
        <div class="grid-2" style="margin-top: 10px;">
            <div><label>Item Type</label><div id="item_box" class="readonly-box"></div><input type="hidden" id="item_type"></div>
            <div><label>Location</label><div id="loc_box" class="readonly-box"></div><input type="hidden" id="location"></div>
        </div>
        <div class="grid-2" style="margin-top: 10px;">
            <div><label>Alum Req (Rem)</label><div id="alum_req_box" class="readonly-box"></div><input type="hidden" id="alum_req"></div>
            <div><label>Glass Fixed Req (Rem)</label><div id="glass_fixed_req_box" class="readonly-box"></div><input type="hidden" id="glass_fixed_req"></div>
        </div>
        <div style="margin-top: 10px;"><label>Glass Shutter Req (Rem)</label><div id="glass_shutter_req_box" class="readonly-box"></div><input type="hidden" id="glass_shutter_req"></div>
        <hr>
        <div class="grid-2">
            <div><label>Alum Installed</label><select id="alum_inst" required><option value="0">0</option></select></div>
            <div><label>Glass Fixed Inst</label><select id="glass_fixed_inst" required><option value="0">0</option></select></div>
        </div>
        <div style="margin-top: 10px;"><label>Glass Shutter Inst</label><select id="glass_shutter_inst" required><option value="0">0</option></select></div>
        <div style="margin-top: 15px;"><label>Note / Status for this item</label><input type="text" id="item_notes" placeholder="e.g. Broken glass, Waiting for material"></div>
        <button type="button" class="btn-add" onclick="addToCart()">➕ Add to Submit List</button>
    </div>

    <div id="cart_section" class="cart-box hidden">
        <h3>Items to Submit:</h3>
        <div id="cart_list"></div>
        <label>General Notes for this submission (Optional)</label>
        <input type="text" id="general_notes" placeholder="e.g. General note for the whole batch">
        <button type="button" class="btn-submit" onclick="submitAll()">SUBMIT ALL</button>
    </div>

    <script>
        if ('serviceWorker' in navigator) { window.addEventListener('load', () => { navigator.serviceWorker.register('/service-worker.js'); }); }
        let cart = []; let db; 

        function showToast(message, isSuccess = false) {
            const toast = document.getElementById("toast");
            toast.innerText = message;
            toast.style.backgroundColor = isSuccess ? "#5cb85c" : "#2b3a4a";
            toast.className = "show";
            setTimeout(function(){ toast.className = toast.className.replace("show", ""); }, 3000);
        }

        function resetForm() {
            document.getElementById('team_leader').value = '';
            document.getElementById('general_notes').value = '';
            document.getElementById('zone').value = '';
            document.getElementById('villa_type').innerHTML = '<option value="">Select Type</option>';
            document.getElementById('villa_no').innerHTML = '<option value="">Select Villa</option>';
            document.getElementById('level').innerHTML = '<option value="">Select Level</option>';
            document.getElementById('cw_code').innerHTML = '<option value="">Select CW Code</option>';
            document.getElementById('villa_type').disabled = true;
            document.getElementById('villa_no').disabled = true;
            document.getElementById('level').disabled = true;
            document.getElementById('cw_code').disabled = true;
            document.getElementById('isometric_container').innerHTML = '';
            document.getElementById('villa_type_tables_container').innerHTML = '';
            document.getElementById('isometric_container').classList.add('hidden');
            document.getElementById('villa_type_tables_container').classList.add('hidden');
            document.getElementById('floor_plan_container').classList.add('hidden');
            document.getElementById('details_section').classList.add('hidden');
            document.getElementById('cart_section').classList.add('hidden');
            document.getElementById('cart_list').innerHTML = '';
            cart = [];
        }

        const dbPromise = new Promise((resolve, reject) => {
            const request = indexedDB.open("OfflineImagesDB", 22);
            request.onerror = (event) => reject(event.target.error);
            request.onsuccess = (event) => { 
                db = event.target.result; 
                resolve(db); 

                const transaction = db.transaction("villa_views", "readonly");
                const store = transaction.objectStore("villa_views");
                const req = store.get("master_data_json");
                req.onsuccess = (e) => {
                    if (e.target.result) {
                        document.getElementById('downloadOfflineBtn').style.display = 'none';
                        document.getElementById('downloadStatus').style.display = 'block';
                    }
                };
            };
            request.onupgradeneeded = (event) => {
                const db = event.target.result;
                if (!db.objectStoreNames.contains("unit_images")) db.createObjectStore("unit_images");
                if (!db.objectStoreNames.contains("floor_plans")) db.createObjectStore("floor_plans");
                if (!db.objectStoreNames.contains("villa_views")) db.createObjectStore("villa_views");
                if (!db.objectStoreNames.contains("progress_summary")) db.createObjectStore("progress_summary");
            };
        });

        window.addEventListener('online', () => {
            showToast("Network restored. Auto-syncing...");
            setTimeout(checkPendingData, 2000); 
        });
        window.addEventListener('offline', checkPendingData);
        document.addEventListener('DOMContentLoaded', checkPendingData);

        async function checkPendingData() {
            const pending = JSON.parse(localStorage.getItem('pending_submissions') || "[]");
            const syncBtn = document.getElementById('syncBtn');
            const syncCount = document.getElementById('syncCount');

            if (pending.length > 0) {
                syncBtn.classList.remove('hidden');
                syncBtn.classList.add('has-data');
                syncCount.innerText = pending.length;
                if (navigator.onLine) { await syncPendingData(); }
            } else {
                syncBtn.classList.add('hidden');
                syncBtn.classList.remove('has-data');
            }
        }

        async function syncPendingData() {
            if (!navigator.onLine) { return; } 
            let pending = JSON.parse(localStorage.getItem('pending_submissions') || "[]");
            if (pending.length === 0) return;

            const syncBtn = document.getElementById('syncBtn');
            syncBtn.innerText = "Syncing... Please wait.";
            syncBtn.disabled = true;
            let successCount = 0;

            for (let i = 0; i < pending.length; i++) {
                try {
                    const res = await fetch('/submit', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(pending[i]) });
                    const jsonRes = await res.json();
                    if (res.ok && jsonRes.status === 'success') { 
                        successCount++; 
                    } else {
                        console.error("Sync failed for item", pending[i], jsonRes);
                    }
                } catch (e) { console.error("Failed to sync item", e); }
            }

            if (successCount === pending.length) {
                localStorage.setItem('pending_submissions', "[]");
                showToast("All pending data synced successfully!", true);
                await fetchAndSaveProgressSummary();
            } else {
                const remaining = pending.slice(successCount);
                localStorage.setItem('pending_submissions', JSON.stringify(remaining));
                showToast(`Synced ${successCount} items, but ${remaining.length} failed.`);
            }
            syncBtn.disabled = false;
            syncBtn.innerText = "🔄 Sync Pending Data";
            checkPendingData(); 
        }

        async function fetchAndSaveProgressSummary() {
            try {
                const res = await fetch('/api/progress-summary');
                if (res.ok) {
                    const data = await res.json();
                    const database = await dbPromise;
                    return new Promise((resolve, reject) => {
                        const transaction = database.transaction("progress_summary", "readwrite");
                        const store = transaction.objectStore("progress_summary");
                        const request = store.put(data, "summary_json");
                        request.onsuccess = () => resolve();
                        request.onerror = (e) => reject(e.target.error);
                    });
                }
            } catch (e) { console.log("Failed to fetch summary", e); }
        }

        async function saveImageToDB(storeName, key, blob) {
            const database = await dbPromise;
            return new Promise((resolve, reject) => {
                const transaction = database.transaction(storeName, "readwrite");
                const store = transaction.objectStore(storeName);
                const request = store.put(blob, key);
                request.onsuccess = () => resolve();
                request.onerror = (e) => reject(e.target.error);
            });
        }

        async function getImageFromDB(storeName, key) {
            const database = await dbPromise;
            return new Promise((resolve, reject) => {
                const transaction = database.transaction(storeName, "readonly");
                const store = transaction.objectStore(storeName);
                const request = store.get(key);
                request.onsuccess = (event) => resolve(event.target.result);
                request.onerror = (e) => reject(e.target.error);
            });
        }

        async function saveOfflineDataToDB(data) {
            const database = await dbPromise;
            return new Promise((resolve, reject) => {
                const transaction = database.transaction("villa_views", "readwrite");
                const store = transaction.objectStore("villa_views");
                const request = store.put(data, "master_data_json");
                request.onsuccess = () => resolve();
                request.onerror = (e) => reject(e.target.error);
            });
        }

        async function getOfflineData() {
            const database = await dbPromise;
            return new Promise((resolve, reject) => {
                const transaction = database.transaction("villa_views", "readonly");
                const store = transaction.objectStore("villa_views");
                const request = store.get("master_data_json");
                request.onsuccess = (event) => resolve(event.target.result);
                request.onerror = (e) => reject(e.target.error);
            });
        }

        async function openImageFromDB(event, storeName, imageKey) {
            event.preventDefault();
            if (!imageKey) return;
            if (imageKey.startsWith('http')) { window.open(imageKey, '_blank'); } 
            else {
                const blob = await getImageFromDB(storeName, imageKey);
                if (blob) {
                    const url = URL.createObjectURL(blob);
                    const w = window.open("");
                    w.document.write(`<img src="${url}" style="width:100%;">`);
                } else {
                    const mapName = storeName === 'floor_plans' ? 'offline_floor_map' : (storeName === 'unit_images' ? 'offline_unit_map' : 'offline_villa_views_map');
                    const imageMap = JSON.parse(localStorage.getItem(mapName) || "{}");
                    const originalUrl = Object.keys(imageMap).find(key => imageMap[key] === imageKey);
                    if (originalUrl) window.open(originalUrl, '_blank');
                    else showToast("Image missing offline.");
                }
            }
        }

        async function downloadWithRetry(url, retries = 5) {
            for (let i = 0; i < retries; i++) {
                try {
                    const res = await fetch(url);
                    if (res.ok) {
                        const contentType = res.headers.get("content-type");
                        if (contentType && contentType.includes("text/html")) { console.log("Got HTML instead of image, retrying..."); } 
                        else { return await res.blob(); }
                    }
                } catch (e) { console.log(`Retry ${i+1} failed for ${url}`); }
                await new Promise(r => setTimeout(r, 2000)); 
            }
            return null; 
        }

        async function downloadOfflineData() {
            const btn = document.getElementById('downloadOfflineBtn'); const status = document.getElementById('downloadStatus');
            btn.innerText = "Connecting to server..."; btn.disabled = true;
            try {
                const res = await fetch('/api/download-all');
                if (!res.ok) throw new Error(`Server returned ${res.status}`);
                const data = await res.json();
                await saveOfflineDataToDB(data);
                await fetchAndSaveProgressSummary();

                const floorPlanUrls = [...new Set(data.map(item => item.floor_plan_url).filter(url => url && url.trim() !== ""))];
                let floorMap = JSON.parse(localStorage.getItem('offline_floor_map') || "{}");
                for (let i = 0; i < floorPlanUrls.length; i++) {
                    const url = floorPlanUrls[i]; const dbKey = `floor_${i}`; 
                    const existingBlob = await getImageFromDB("floor_plans", dbKey);
                    if (existingBlob && floorMap[url] === dbKey) continue;
                    btn.innerText = `Downloading Floor Plans (${i+1}/${floorPlanUrls.length})...`;
                    const blob = await downloadWithRetry(url);
                    if (blob) { await saveImageToDB("floor_plans", dbKey, blob); floorMap[url] = dbKey; }
                    await new Promise(r => setTimeout(r, 500));
                }
                localStorage.setItem('offline_floor_map', JSON.stringify(floorMap));

                let isometricUrls = [];
                data.forEach(item => { if (item.isometric_url) { item.isometric_url.split(',').forEach(url => { if (url.trim() !== "") isometricUrls.push(url.trim()); }); } });
                isometricUrls = [...new Set(isometricUrls)];

                let tableUrls = [];
                data.forEach(item => { if (item.drawing_url) { item.drawing_url.split(',').forEach(url => { if (url.trim() !== "") tableUrls.push(url.trim()); }); } });
                tableUrls = [...new Set(tableUrls)];

                let viewMap = JSON.parse(localStorage.getItem('offline_villa_views_map') || "{}");

                for (let i = 0; i < isometricUrls.length; i++) {
                    const url = isometricUrls[i]; const dbKey = `view_iso_${i}`; 
                    const existingBlob = await getImageFromDB("villa_views", dbKey);
                    if (existingBlob && viewMap[url] === dbKey) continue;
                    btn.innerText = `Downloading Isometric Views (${i+1}/${isometricUrls.length})...`;
                    const blob = await downloadWithRetry(url);
                    if (blob) { await saveImageToDB("villa_views", dbKey, blob); viewMap[url] = dbKey; }
                    await new Promise(r => setTimeout(r, 500));
                }
                for (let i = 0; i < tableUrls.length; i++) {
                    const url = tableUrls[i]; const dbKey = `view_tab_${i}`; 
                    const existingBlob = await getImageFromDB("villa_views", dbKey);
                    if (existingBlob && viewMap[url] === dbKey) continue;
                    btn.innerText = `Downloading Villa Tables (${i+1}/${tableUrls.length})...`;
                    const blob = await downloadWithRetry(url);
                    if (blob) { await saveImageToDB("villa_views", dbKey, blob); viewMap[url] = dbKey; }
                    await new Promise(r => setTimeout(r, 500));
                }
                localStorage.setItem('offline_villa_views_map', JSON.stringify(viewMap));

                const unitImageUrls = [...new Set(data.map(item => item.image_url).filter(url => url && url.trim() !== ""))];
                let unitMap = JSON.parse(localStorage.getItem('offline_unit_map') || "{}");
                for (let i = 0; i < unitImageUrls.length; i++) {
                    const url = unitImageUrls[i]; const dbKey = `unit_${i}`; 
                    const existingBlob = await getImageFromDB("unit_images", dbKey);
                    if (existingBlob && unitMap[url] === dbKey) continue;
                    btn.innerText = `Downloading Unit Images (${i+1}/${unitImageUrls.length})...`;
                    const blob = await downloadWithRetry(url, 3); 
                    if (blob) { await saveImageToDB("unit_images", dbKey, blob); unitMap[url] = dbKey; }
                    if (i > 0 && i % 3 === 0) await new Promise(r => setTimeout(r, 500));
                }
                localStorage.setItem('offline_unit_map', JSON.stringify(unitMap));

                btn.style.display = 'none'; status.style.display = 'block';
                showToast("Success! Data and images saved.", true);
            } catch (error) {
                console.error("Download Error:", error); showToast("Error downloading data: " + error.message);
                btn.innerText = "📥 Download Data for Offline Use"; btn.disabled = false;
            }
        }

        function resetDropdown(id, placeholder) { const select = document.getElementById(id); select.innerHTML = `<option value="">${placeholder}</option>`; select.disabled = true; }

        async function loadVillaTypes() {
            const zone = document.getElementById('zone').value;
            resetDropdown('villa_type', 'Select Type'); resetDropdown('villa_no', 'Select Villa'); resetDropdown('level', 'Select Level'); resetDropdown('cw_code', 'Select CW Code');
            document.getElementById('details_section').classList.add('hidden'); document.getElementById('floor_plan_container').classList.add('hidden');
            document.getElementById('isometric_container').classList.add('hidden'); document.getElementById('villa_type_tables_container').classList.add('hidden');
            if (!zone) return;

            const select = document.getElementById('villa_type'); let types = [];
            const dataOff = await getOfflineData();
            if (dataOff) {
                const filtered = dataOff.filter(item => item.zone === zone);
                const uniqueMap = new Map();
                filtered.forEach(item => {
                    if (!uniqueMap.has(item.villa_type)) {
                        let isoUrls = [];
                        filtered.forEach(f => { if (f.villa_type === item.villa_type && f.isometric_url) { f.isometric_url.split(',').forEach(u => { let c = u.trim(); if (c !== "" && !isoUrls.includes(c)) isoUrls.push(c); }); } });
                        let drawings = [];
                        filtered.forEach(f => { if (f.villa_type === item.villa_type && f.drawing_url) { f.drawing_url.split(',').forEach(u => { let c = u.trim(); if (c !== "" && !drawings.includes(c)) drawings.push(c); }); } });
                        uniqueMap.set(item.villa_type, { iso_urls: isoUrls, drawing_urls: drawings });
                    }
                });
                types = Array.from(uniqueMap, ([villa_type, data]) => ({ villa_type, iso_urls: data.iso_urls, drawing_urls: data.drawing_urls })).sort((a,b) => a.villa_type.localeCompare(b.villa_type));
            }
            types.forEach(item => {
                const option = document.createElement('option');
                option.value = item.villa_type; option.text = item.villa_type;
                option.dataset.iso = JSON.stringify(item.iso_urls); option.dataset.drawings = JSON.stringify(item.drawing_urls); 
                select.appendChild(option);
            });
            select.disabled = false;
        }

        function onVillaTypeChange() {
            const villaTypeSelect = document.getElementById('villa_type');
            const selectedOption = villaTypeSelect.options[villaTypeSelect.selectedIndex];
            let isoUrls = []; try { isoUrls = JSON.parse(selectedOption.dataset.iso); } catch (e) {}
            let drawings = []; try { drawings = JSON.parse(selectedOption.dataset.drawings); } catch (e) {}

            const isoContainer = document.getElementById('isometric_container');
            isoContainer.innerHTML = ''; 
            if (isoUrls && isoUrls.length > 0) {
                isoUrls.forEach((url, index) => {
                    const btn = document.createElement('a'); btn.href = '#'; btn.className = 'view-btn btn-iso';
                    btn.innerText = isoUrls.length > 1 ? `🏠 View Isometric Image ${index + 1}` : `🏠 View Isometric Image`;
                    const viewMap = JSON.parse(localStorage.getItem('offline_villa_views_map') || "{}");
                    const dbKey = viewMap[url] || url;
                    btn.onclick = function(e) { openImageFromDB(e, 'villa_views', dbKey); };
                    isoContainer.appendChild(btn);
                });
                isoContainer.classList.remove('hidden');
            } else { isoContainer.classList.add('hidden'); }

            const tableContainer = document.getElementById('villa_type_tables_container');
            tableContainer.innerHTML = ''; 
            if (drawings && drawings.length > 0) {
                drawings.forEach((url, index) => {
                    const btn = document.createElement('a'); btn.href = '#'; btn.className = 'view-btn btn-table';
                    btn.innerText = drawings.length > 1 ? `📋 Open Villa Table ${index + 1}` : `📋 Open Villa Table`;
                    const viewMap = JSON.parse(localStorage.getItem('offline_villa_views_map') || "{}");
                    const dbKey = viewMap[url] || url;
                    btn.onclick = function(e) { openImageFromDB(e, 'villa_views', dbKey); };
                    tableContainer.appendChild(btn);
                });
                tableContainer.classList.remove('hidden');
            } else { tableContainer.classList.add('hidden'); }
            loadVillas();
        }

        async function loadVillas() {
            const zone = document.getElementById('zone').value; const villa_type = document.getElementById('villa_type').value;
            resetDropdown('villa_no', 'Select Villa'); resetDropdown('level', 'Select Level'); resetDropdown('cw_code', 'Select CW Code');
            document.getElementById('details_section').classList.add('hidden'); document.getElementById('floor_plan_container').classList.add('hidden');
            if (!villa_type) return;
            const select = document.getElementById('villa_no'); let villas = [];
            const dataOff = await getOfflineData();
            if (dataOff) { villas = [...new Set(dataOff.filter(item => item.zone === zone && item.villa_type === villa_type).map(item => item.villa_no))].sort(); }
            villas.forEach(villa => select.innerHTML += `<option value="${villa}">${villa}</option>`);
            select.disabled = false;
        }

        async function loadLevels() {
            const zone = document.getElementById('zone').value; const villa_type = document.getElementById('villa_type').value; const villa_no = document.getElementById('villa_no').value;
            resetDropdown('level', 'Select Level'); resetDropdown('cw_code', 'Select CW Code');
            document.getElementById('details_section').classList.add('hidden'); document.getElementById('floor_plan_container').classList.add('hidden');
            if (!villa_no) return;
            const select = document.getElementById('level'); let levels = [];
            const dataOff = await getOfflineData();
            if (dataOff) {
                const filtered = dataOff.filter(item => item.zone === zone && item.villa_type === villa_type && item.villa_no === villa_no);
                levels = [...new Set(filtered.map(item => item.level))].sort().map(lvl => {
                    const item = filtered.find(i => i.level === lvl);
                    return { level: lvl, floor_plan_url: item ? item.floor_plan_url : "" };
                });
            }
            levels.forEach(lvl => {
                const option = document.createElement('option');
                option.value = lvl.level; option.text = lvl.level; option.dataset.plan = lvl.floor_plan_url || "";
                select.appendChild(option);
            });
            select.disabled = false;
        }

        async function loadCodes() {
            const zone = document.getElementById('zone').value; const villa_type = document.getElementById('villa_type').value; const villa_no = document.getElementById('villa_no').value;
            const levelSelect = document.getElementById('level'); const level = levelSelect.value;
            resetDropdown('cw_code', 'Select CW Code'); document.getElementById('details_section').classList.add('hidden');

            const planContainer = document.getElementById('floor_plan_container'); const planLink = document.getElementById('floor_plan_link');
            const planUrl = levelSelect.options[levelSelect.selectedIndex].dataset.plan;
            planLink.onclick = null; 
            if (planUrl) {
                const floorMap = JSON.parse(localStorage.getItem('offline_floor_map') || "{}");
                const dbKey = floorMap[planUrl] || planUrl;
                planLink.onclick = function(e) { openImageFromDB(e, 'floor_plans', dbKey); };
                planContainer.classList.remove('hidden');
            } else { planContainer.classList.add('hidden'); }

            if (!level) return;
            const select = document.getElementById('cw_code'); let codes = [];
            const dataOff = await getOfflineData();

            const database = await dbPromise;
            const summary = await new Promise((resolve, reject) => {
                const transaction = database.transaction("progress_summary", "readonly");
                const store = transaction.objectStore("progress_summary");
                const request = store.get("summary_json");
                request.onsuccess = (event) => resolve(event.target.result);
                request.onerror = (e) => reject(e.target.error);
            });

            if (dataOff) {
                const filtered = dataOff.filter(item => item.zone === zone && item.villa_type === villa_type && item.villa_no === villa_no && item.level === level);

                codes = filtered.map(item => {
                    let is_completed = false;
                    if (summary) {
                        const prog = summary.find(p => p.zone === zone && p.villa_type === villa_type && p.villa_no === villa_no && p.level === level && p.cw_code === item.cw_code);
                        if (prog) {
                            const inst_alum = prog.alum_inst || 0;
                            const inst_gfix = prog.glass_fixed_inst || 0;
                            const inst_gshut = prog.glass_shutter_inst || 0;
                            is_completed = (inst_alum >= item.alum_req) && (inst_gfix >= item.glass_fixed_req) && (inst_gshut >= item.glass_shutter_req);
                        }
                    }
                    return { cw_code: item.cw_code, is_completed: is_completed };
                });
            }

            codes.forEach(item => { 
                const option = document.createElement('option');
                option.value = item.cw_code;
                option.text = item.is_completed ? `${item.cw_code} (Completed)` : item.cw_code;
                if (item.is_completed) { option.disabled = true; option.style.color = "#155724"; option.style.fontWeight = "bold"; }
                select.appendChild(option);
            });
            select.disabled = false;
        }

        async function loadDetails() {
            const zone = document.getElementById('zone').value; const villa_type = document.getElementById('villa_type').value; const villa_no = document.getElementById('villa_no').value;
            const level = document.getElementById('level').value; const cw_code = document.getElementById('cw_code').value;
            if (!cw_code) { document.getElementById('details_section').classList.add('hidden'); return; }
            let itemData = null; let details = null;
            const dataOff = await getOfflineData();

            const database = await dbPromise;
            const summary = await new Promise((resolve, reject) => {
                const transaction = database.transaction("progress_summary", "readonly");
                const store = transaction.objectStore("progress_summary");
                const request = store.get("summary_json");
                request.onsuccess = (event) => resolve(event.target.result);
                request.onerror = (e) => reject(e.target.error);
            });

            if (dataOff) {
                const filtered = dataOff.filter(item => item.zone === zone && item.villa_type === villa_type && item.villa_no === villa_no && item.level === level && item.cw_code === cw_code);
                if (filtered.length > 0) {
                    const item = filtered[0];

                    let rem_alum = item.alum_req;
                    let rem_gfix = item.glass_fixed_req;
                    let rem_gshut = item.glass_shutter_req;

                    if (summary) {
                        const prog = summary.find(p => p.zone === zone && p.villa_type === villa_type && p.villa_no === villa_no && p.level === level && p.cw_code === item.cw_code);
                        if (prog) {
                            rem_alum = Math.max(0, item.alum_req - (prog.alum_inst || 0));
                            rem_gfix = Math.max(0, item.glass_fixed_req - (prog.glass_fixed_inst || 0));
                            rem_gshut = Math.max(0, item.glass_shutter_req - (prog.glass_shutter_inst || 0));
                        }
                    }

                    itemData = { 
                        rem_alum: rem_alum, 
                        rem_gfix: rem_gfix, 
                        rem_gshut: rem_gshut,
                        req_alum: item.alum_req,
                        req_gfix: item.glass_fixed_req,
                        req_gshut: item.glass_shutter_req
                    };
                    details = item;
                }
            }
            if (itemData && details) {
                document.getElementById('desc_box').innerText = details.description || "";
                document.getElementById('description').value = details.description || "";
                const imgContainer = document.getElementById('image_container'); const imgElement = document.getElementById('cw_image'); const imgLink = document.getElementById('cw_image_link');
                if (details.image_url) {
                    const unitMap = JSON.parse(localStorage.getItem('offline_unit_map') || "{}");
                    const dbKey = unitMap[details.image_url];
                    if (dbKey) {
                        const blob = await getImageFromDB('unit_images', dbKey);
                        if (blob) { imgElement.src = URL.createObjectURL(blob); imgLink.setAttribute('data-url', dbKey); imgLink.onclick = function(e) { openImageFromDB(e, 'unit_images', dbKey); }; }
                        else { imgElement.src = ""; imgLink.setAttribute('data-url', ""); }
                    } else { imgElement.src = ""; imgLink.setAttribute('data-url', ""); }
                    imgContainer.classList.remove('hidden');
                } else { imgElement.src = ""; imgLink.setAttribute('data-url', ""); imgContainer.classList.add('hidden'); }
                document.getElementById('item_box').innerText = details.item_type || ""; document.getElementById('item_type').value = details.item_type || "";
                document.getElementById('loc_box').innerText = details.location || ""; document.getElementById('location').value = details.location || "";

                document.getElementById('alum_req_box').innerText = itemData.rem_alum;
                document.getElementById('alum_req').value = itemData.rem_alum;
                document.getElementById('glass_fixed_req_box').innerText = itemData.rem_gfix;
                document.getElementById('glass_fixed_req').value = itemData.rem_gfix;
                document.getElementById('glass_shutter_req_box').innerText = itemData.rem_gshut;
                document.getElementById('glass_shutter_req').value = itemData.rem_gshut;

                const alumSelect = document.getElementById('alum_inst'); const gfixSelect = document.getElementById('glass_fixed_inst'); const gshutSelect = document.getElementById('glass_shutter_inst');

                alumSelect.innerHTML = ''; gfixSelect.innerHTML = ''; gshutSelect.innerHTML = '';
                alumSelect.classList.remove('done-select'); gfixSelect.classList.remove('done-select'); gshutSelect.classList.remove('done-select');

                if (itemData.req_alum > 0 && itemData.rem_alum === 0) {
                    alumSelect.innerHTML = `<option value="0">0 (Done)</option>`;
                    alumSelect.disabled = true;
                    alumSelect.classList.add('done-select');
                } 
                else if (itemData.req_alum === 0) {
                    alumSelect.innerHTML = `<option value="0">0</option>`;
                    alumSelect.disabled = true;
                } 
                else {
                    alumSelect.innerHTML = '<option value="0">0</option>';
                    for (let i = 1; i <= itemData.rem_alum; i++) alumSelect.innerHTML += `<option value="${i}">${i}</option>`;
                    alumSelect.disabled = false;
                }

                if (itemData.req_gfix > 0 && itemData.rem_gfix === 0) {
                    gfixSelect.innerHTML = `<option value="0">0 (Done)</option>`;
                    gfixSelect.disabled = true;
                    gfixSelect.classList.add('done-select');
                } 
                else if (itemData.req_gfix === 0) {
                    gfixSelect.innerHTML = `<option value="0">0</option>`;
                    gfixSelect.disabled = true;
                } 
                else {
                    gfixSelect.innerHTML = '<option value="0">0</option>';
                    for (let i = 1; i <= itemData.rem_gfix; i++) gfixSelect.innerHTML += `<option value="${i}">${i}</option>`;
                    gfixSelect.disabled = false;
                }

                if (itemData.req_gshut > 0 && itemData.rem_gshut === 0) {
                    gshutSelect.innerHTML = `<option value="0">0 (Done)</option>`;
                    gshutSelect.disabled = true;
                    gshutSelect.classList.add('done-select');
                } 
                else if (itemData.req_gshut === 0) {
                    gshutSelect.innerHTML = `<option value="0">0</option>`;
                    gshutSelect.disabled = true;
                } 
                else {
                    gshutSelect.innerHTML = '<option value="0">0</option>';
                    for (let i = 1; i <= itemData.rem_gshut; i++) gshutSelect.innerHTML += `<option value="${i}">${i}</option>`;
                    gshutSelect.disabled = false;
                }

                document.getElementById('item_notes').value = ""; document.getElementById('details_section').classList.remove('hidden');
            }
        }

        function addToCart() {
            const cw_code = document.getElementById('cw_code').value;
            const currentVillaType = document.getElementById('villa_type').value;
            const currentVillaNo = document.getElementById('villa_no').value;
            const currentLevel = document.getElementById('level').value;

            const isDuplicateInCart = cart.some(item => 
                item.cw_code === cw_code && item.villa_type === currentVillaType && item.villa_no === currentVillaNo && item.level === currentLevel
            );

            const pending = JSON.parse(localStorage.getItem('pending_submissions') || "[]");
            const isDuplicateInPending = pending.some(sub => 
                sub.zone === document.getElementById('zone').value &&
                sub.villa_type === currentVillaType &&
                sub.villa_no === currentVillaNo &&
                sub.level === currentLevel &&
                sub.items.some(i => i.cw_code === cw_code)
            );

            if (isDuplicateInCart || isDuplicateInPending) { 
                showToast("This exact CW Code is already in your list OR waiting to sync!", true); 
                return; 
            }

            const item = {
                cw_code: cw_code, 
                villa_type: currentVillaType,
                villa_no: currentVillaNo,
                level: currentLevel,
                description: document.getElementById('description').value, 
                item_type: document.getElementById('item_type').value, 
                location: document.getElementById('location').value,
                alum_req: parseInt(document.getElementById('alum_req').value) || 0, 
                glass_fixed_req: parseInt(document.getElementById('glass_fixed_req').value) || 0, 
                glass_shutter_req: parseInt(document.getElementById('glass_shutter_req').value) || 0,
                alum_inst: parseInt(document.getElementById('alum_inst').value) || 0, 
                glass_fixed_inst: parseInt(document.getElementById('glass_fixed_inst').value) || 0, 
                glass_shutter_inst: parseInt(document.getElementById('glass_shutter_inst').value) || 0,
                item_notes: document.getElementById('item_notes').value 
            };

            cart.push(item); 
            renderCart(); 
            document.getElementById('cw_code').value = ""; 
            document.getElementById('details_section').classList.add('hidden');
        }

        function removeFromCart(index) { cart.splice(index, 1); renderCart(); }

        function renderCart() {
            const cartSection = document.getElementById('cart_section'); const list = document.getElementById('cart_list');
            if (cart.length === 0) { cartSection.classList.add('hidden'); return; }
            cartSection.classList.remove('hidden'); list.innerHTML = ""; 
            cart.forEach((item, index) => {
                let noteHtml = item.item_notes ? `<br><span style="color: #dc3545; font-weight: bold;">Note: ${item.item_notes}</span>` : '';
                list.innerHTML += `
                    <div class="cart-item">
                        <div>
                            <strong>${item.villa_type} | Villa ${item.villa_no} | ${item.level}</strong><br>
                            <span style="color: #3b536b; font-weight: bold;">${item.cw_code}</span> - ${item.location}<br>
                            <small>Alum Inst: ${item.alum_inst}, Glass Fix Inst: ${item.glass_fixed_inst}, Glass Shut Inst: ${item.glass_shutter_inst}</small>
                            ${noteHtml}
                        </div>
                        <button type="button" class="btn-remove" onclick="removeFromCart(${index})">❌</button>
                    </div>
                `;
            });
        }

        async function submitAll() {
            const team_leader = document.getElementById('team_leader').value;
            if (!team_leader) { showToast("Please enter Team Leader Name first!"); return; }
            if (cart.length === 0) { showToast("Please add at least one CW Code to the list!"); return; }

            const submitBtn = document.querySelector('.btn-submit'); 
            submitBtn.disabled = true; 
            submitBtn.innerText = "SUBMITTING...";

            const payload = {
                team_leader: team_leader, 
                zone: document.getElementById('zone').value, 
                villa_type: document.getElementById('villa_type').value,
                villa_no: document.getElementById('villa_no').value, 
                level: document.getElementById('level').value, 
                general_notes: document.getElementById('general_notes').value, 
                items: cart
            };

            if (!navigator.onLine) {
                const pending = JSON.parse(localStorage.getItem('pending_submissions') || "[]");
                pending.push(payload); 
                localStorage.setItem('pending_submissions', JSON.stringify(pending));

                showToast("Saved to phone! Will sync when online.", true);

                resetForm(); 
                submitBtn.disabled = false; 
                submitBtn.innerText = "SUBMIT ALL";
                checkPendingData();
                return;
            }

            try {
                const res = await fetch('/submit', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
                const jsonRes = await res.json();

                if (res.ok && jsonRes.status === 'success') { 
                    showToast("Submitted successfully!", true);
                    resetForm(); 
                } 
                else { 
                    const pending = JSON.parse(localStorage.getItem('pending_submissions') || "[]");
                    pending.push(payload); 
                    localStorage.setItem('pending_submissions', JSON.stringify(pending));

                    showToast("Server error! Saved to phone queue.", true);

                    resetForm(); 
                    submitBtn.disabled = false; 
                    submitBtn.innerText = "SUBMIT ALL";
                    checkPendingData();
                }
            } catch (error) {
                const pending = JSON.parse(localStorage.getItem('pending_submissions') || "[]");
                pending.push(payload); 
                localStorage.setItem('pending_submissions', JSON.stringify(pending));

                showToast("Network error! Saved to phone queue.", true);

                resetForm(); 
                submitBtn.disabled = false; 
                submitBtn.innerText = "SUBMIT ALL";
                checkPendingData();
            }
        }
    </script>
</body>
</html>
"""

with open("templates/form.html", "w", encoding="utf-8") as f:
    f.write(html_code)

# 2. UPDATE MANIFEST.JSON
manifest = {
    "name": "ALu-Units / Frame & Glass - Progress",
    "short_name": "ALu Progress",
    "start_url": "/",
    "display": "standalone",
    "background_color": "#f4f6f8",
    "theme_color": "#3b536b",
    "icons": [
        {
            "src": "https://cdn-icons-png.flaticon.com/512/3142/3142739.png",
            "sizes": "512x512",
            "type": "image/png"
        }
    ]
}

with open("templates/manifest.json", "w", encoding="utf-8") as f:
    json.dump(manifest, f, indent=4)

print("✅ Branding updated successfully!")