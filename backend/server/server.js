const express = require('express');
const path = require('path');
const fs = require('fs');

const app = express();
const PORT = process.env.PORT || 3000;

app.use(express.json());
// Статичні файли знаходяться в папці frontend (../../frontend)
app.use(express.static(path.join(__dirname, '../../frontend')));

// Файл нотаток знаходиться в папці data (../../data/notes.json)
const NOTES_FILE = path.join(__dirname, '../../data/notes.json');

// Get notes
app.get('/api/notes', (req, res) => {
    fs.readFile(NOTES_FILE, 'utf8', (err, data) => {
        if (err) return res.json([]);
        try {
            res.json(JSON.parse(data));
        } catch {
            res.json([]);
        }
    });
});

// Save notes
app.post('/api/notes', (req, res) => {
    fs.writeFile(NOTES_FILE, JSON.stringify(req.body || []), err => {
        if (err) return res.status(500).json({ error: 'Failed to save notes' });
        res.json({ success: true });
    });
});

app.listen(PORT, () => {
    console.log(`Server running on http://localhost:${PORT}`);
});
