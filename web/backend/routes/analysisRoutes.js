const express = require('express');
const router = express.Router();
const analysisController = require('../controllers/analysisController');

router.get('/word', analysisController.getWordStats);
router.get('/page', analysisController.getPageStats);
router.get('/graph', analysisController.getLinkGraph);
router.get('/all', analysisController.getAllAnalytics);

module.exports = router;