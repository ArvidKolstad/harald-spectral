# harald-spectral

Retrieval-augmented outcome prediction for Swedish tenancy disputes (hyrestvister).

## About

This project investigates whether retrieval-augmented language models can predict
the outcome of Swedish rental disputes under Jordabalken 12 kap. (hyreslagen), and
whether their reasoning cites the law the court actually relied on.

The focus is on decisions from Svea hovrätt in case types with a clear
bifall/avslag outcome, such as lägenhetsbyte, andrahandsuthyrning and
förlängning av hyresavtal.

Systems range from simple baselines to an LLM agent that can search law text and
earlier cases. They are evaluated on outcome prediction, retrieval quality and
citation accuracy.

## Repository structure

    data/        case data (not tracked by git)
    src/         source code
    results/     evaluation outputs

## Getting started

Setup instructions will be added as the project develops.
