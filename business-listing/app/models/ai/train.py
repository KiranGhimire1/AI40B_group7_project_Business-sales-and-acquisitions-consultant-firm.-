"""Trains the assistant to tell which topic a question is about:  python -m app.models.ai.train

  English  the Hugging Face model turns each question into 384 numbers, and we train a classifier on them
  Nepali   we train on pieces of 2 to 4 letters, which still match when the listener hears a word a bit wrong
"""
import sys

import numpy as np

from app.models.ai.training_questions import ENGLISH, NEPALI, ROMAN
from app.models.services.meaning_model import MeaningModel
from app.models.services.topic_classifier import CLASSIFIER_FILE, letter_pieces

TOPICS = list(ENGLISH)


def fit(inputs, labels, keep_small, steps=600, speed=0.05):
    """Softmax regression with the Adam method. keep_small stops it from learning single examples by heart."""
    wanted = np.eye(len(TOPICS), dtype=np.float32)[labels]
    fairness = (1 / np.maximum(wanted.sum(0), 1))[labels]  # topics with many examples do not get more say
    fairness = (fairness / fairness.sum())[:, None].astype(np.float32)
    table = np.zeros((inputs.shape[1] + 1, len(TOPICS)), np.float32)  # the last row is the starting point
    inputs = np.hstack([inputs, np.ones((len(inputs), 1), np.float32)])
    average, spread = np.zeros_like(table), np.zeros_like(table)
    for step in range(1, steps + 1):
        scores = inputs @ table
        chance = np.exp(scores - scores.max(1, keepdims=True))
        chance /= chance.sum(1, keepdims=True)
        slope = inputs.T @ ((chance - wanted) * fairness) + keep_small * table
        average = 0.9 * average + 0.1 * slope
        spread = 0.999 * spread + 0.001 * slope ** 2
        table -= speed * (average / (1 - 0.9 ** step)) / (np.sqrt(spread / (1 - 0.999 ** step)) + 1e-8)
    return table


def examples(*groups):
    pairs = [(text, TOPICS.index(topic)) for group in groups for topic, texts in group.items() for text in texts]
    return [text for text, _ in pairs], np.array([label for _, label in pairs])


def main():
    model = MeaningModel()
    texts, labels = examples(ENGLISH)
    english = fit(np.stack([model.meaning(t) for t in texts]).astype(np.float32), labels, 2e-4)
    nepali_texts, nepali_labels = examples(NEPALI, ROMAN)
    nepali = fit(np.stack([letter_pieces(t) for t in nepali_texts]), nepali_labels, 1e-4)
    np.savez_compressed(CLASSIFIER_FILE, topics=np.array(TOPICS), english=english.astype(np.float16),
                        nepali=nepali.astype(np.float16))
    print(f"Trained on {len(texts)} English and {len(nepali_texts)} Nepali questions.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
