# Spec: Solar Ops Assistant

## Problem
Staff at a solar installer lose time hunting through policies and asking the office for answers. A general chatbot would make it worse: it could show pay or margin data to the wrong person, invent a policy, or book a crew nobody approved.

## User
Sales reps, install crews, operations managers and finance staff at a fictional installer, Sunfield Solar.

## What it does
- Answers policy and process questions, with the source section attached.
- Looks up a job by number.
- Requests a site visit, which a manager approves or declines.

## Why it adds value
People get an answer they can check, and managers keep control of the calendar. Permissions and approvals are enforced in code, so they don't depend on the model behaving.

## Acceptance criteria
1. A restricted section never reaches the model for a role that can't read it.
2. A policy answer is shown only if every paragraph cites a document section that was really retrieved, and it contains no made-up section ids.
3. Nothing reaches the calendar without approval from an operations manager who didn't ask for it.
4. Rules are checked again at approval time.
5. Removing the permission filter, the citation check, the approval step or any approval rule makes the evals fail.
6. It runs with no API key and nothing to install beyond Python.

## Out of scope
Real sign-in, real calendars, connecting to a live CRM, customer-facing chat.

## Target role
Forward deployed engineer, solutions architect.
