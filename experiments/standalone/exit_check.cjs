// Deliberately exit the synthetic shell at the account gate without the close handshake.
const { app } = require('electron');
const events = require('./main.cjs');
events.once('shown', () => {
  console.log('AT_GATE');
  process.stdin.once('data', () => app.exit(17));
});
