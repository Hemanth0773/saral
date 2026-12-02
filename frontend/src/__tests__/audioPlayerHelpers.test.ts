import test from 'node:test';
import assert from 'node:assert/strict';

import {
  voiceLabelFor,
  progressPercent,
  formatTime,
} from '../components/audioPlayerHelpers.ts';

test('voice label reflects the selected language, not a hardcoded default', () => {
  assert.equal(voiceLabelFor('en'), 'English US');
  assert.equal(voiceLabelFor('kn'), 'Kannada Neural');
  assert.equal(voiceLabelFor('hi'), 'Hindi Neural');
  assert.equal(voiceLabelFor('te'), 'Telugu Neural');
  assert.equal(voiceLabelFor('ta'), 'Tamil Neural');
  assert.equal(voiceLabelFor('ml'), 'Malayalam Neural');
  assert.equal(voiceLabelFor('mr'), 'Marathi Neural');
  assert.equal(voiceLabelFor('bn'), 'Bengali Neural');
  assert.equal(voiceLabelFor('gu'), 'Gujarati Neural');
  assert.equal(voiceLabelFor('pa'), 'Punjabi (Multilingual)');
  assert.equal(voiceLabelFor('or'), 'Odia (Unsupported)');
  assert.equal(voiceLabelFor('ur'), 'Urdu Neural');
});

test('voice label falls back to the code for unknown languages', () => {
  assert.equal(voiceLabelFor('zz'), 'zz');
});

test('progress moves forward with current time', () => {
  assert.equal(progressPercent(0, 100), 0);
  assert.equal(progressPercent(25, 100), 25);
  assert.equal(progressPercent(50, 100), 50);
  assert.equal(progressPercent(100, 100), 100);
});

test('progress is clamped to 100 and safe with invalid duration', () => {
  assert.equal(progressPercent(150, 100), 100);
  assert.equal(progressPercent(50, 0), 0);
  assert.equal(progressPercent(50, Number.NaN), 0);
  assert.equal(progressPercent(Number.NaN, 100), 0);
});

test('formatTime renders m:ss and handles invalid input', () => {
  assert.equal(formatTime(0), '0:00');
  assert.equal(formatTime(65), '1:05');
  assert.equal(formatTime(125), '2:05');
  assert.equal(formatTime(Number.NaN), '0:00');
  assert.equal(formatTime(-5), '0:00');
});