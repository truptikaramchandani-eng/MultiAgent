# Multi-Agent Salesforce Solutioning System

## 🎯 Objective

Build an AI-powered multi-agent pipeline that processes a requirement document and produces a Salesforce solution using three sequential agents:

1. Requirement Analysis Agent (Business Analyst)
2. Scope Understanding Agent (Functional Consultant)
3. Solution Design Agent (Technical Architect)

Each agent must:

* Accept structured input
* Return structured JSON output
* Pass output to the next agent

---

## 🧠 Pipeline Flow

Requirement Input → Requirement Agent → Scope Agent → Solution Agent → Output

---

## 📦 Functional Requirements

### Input

* Upload requirement document (PDF/Text) OR paste text

### Salesforce Connection

* UI to input:

  * Username
  * Password
* Authenticate (or mock)
* Fetch metadata:

  * Objects
  * Fields
  * Relationships

---

## 🤖 Agent Responsibilities

### 1. Requirement Analysis Agent

#### Input:

* Raw requirement text

#### Output:

```
{
  "business_requirements": [],
  "functional_requirements": [],
  "users": [],
  "entities": [],
  "inputs": [],
  "outputs": []
}
```

---

### 2. Scope Understanding Agent

#### Input:

* Requirement Agent output

#### Output:

```
{
  "in_scope": [],
  "out_of_scope": [],
  "assumptions": [],
  "dependencies": []
}
```

---

### 3. Solution Design Agent

#### Input:

* Scope output
* Salesforce metadata

#### Output:

```
{
  "architecture": {
    "lwc": [],
    "apex": [],
    "flows": []
  },
  "data_model": [],
  "integrations": []
}
```

---

## 🧰 Tooling Architecture

Each agent must have its own:

* tools.py → tool definitions (schema)
* tool_impl.py → tool logic

Shared tools must be placed in:

```
shared_tools/
```

---

## 🏗️ Project Structure

```
multi_agent_salesforce/

├── agents/
│   ├── requirement_agent/
│   │   ├── agent.py
│   │   ├── prompt.py
│   │   ├── schema.py
│   │   ├── formatter.py
│   │   ├── tools.py
│   │   └── tool_impl.py
│   │
│   ├── scope_agent/
│   │   ├── agent.py
│   │   ├── prompt.py
│   │   ├── schema.py
│   │   ├── formatter.py
│   │   ├── tools.py
│   │   └── tool_impl.py
│   │
│   ├── solution_agent/
│   │   ├── agent.py
│   │   ├── prompt.py
│   │   ├── schema.py
│   │   ├── formatter.py
│   │   ├── tools.py
│   │   └── tool_impl.py
│
├── core/
│   ├── planner.py
│   ├── executor.py
│   ├── pipeline.py
│   └── registry.py
│
├── shared_tools/
│   ├── salesforce_tool.py
│   ├── document_parser.py
│   └── metadata_helper.py
│
├── ui/
│   └── app.py
│
├── logs/
│
└── main.py
```

---

## ⚙️ Core Components

### planner.py

Defines execution order:
Requirement → Scope → Solution

---

### executor.py

* Executes each agent
* Passes output to next agent

---

### pipeline.py

* Full orchestration
* Handles:

  * Input
  * Metadata fetch
  * Agent chaining

---

### registry.py

* Maps tool names → functions

---

## 🧪 UI Requirements

UI must allow:

* Upload requirement
* Connect Salesforce
* Run pipeline

Display 3 sections:

1. Requirement Analysis
2. Scope Understanding
3. Solution Design

---

## ⚠️ Rules

* Do NOT skip steps
* Do NOT mix agent responsibilities
* Prefer standard Salesforce objects
* Use metadata in solution design
* Ensure outputs are JSON and structured

---

## 🚀 Success Criteria

* All 3 agents run sequentially
* Each output is visible separately
* Metadata is used in solution design
* System is modular and extensible
