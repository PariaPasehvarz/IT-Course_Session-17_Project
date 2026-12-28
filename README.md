# Service-Oriented Architecture – IT Fundamentals Assignment

This repository contains the implementation and documentation for the Service-Oriented Architecture assignment of the IT Fundamentals course at the University of Tehran.

## Student Information

- **Name:** Paria Pasehvarz
- **Student ID:** 810101393
- **Department:** Electrical and Computer Engineering, University of Tehran
- **Course:** IT Fundamentals

## Assignment Overview

The assignment is organized into three stages:

### Step 1 – ESB Comparison

A comparative study of three Enterprise Service Bus (ESB) solutions:

- Apache Synapse
- WSO2 Enterprise Integrator
- MuleSoft Anypoint Platform

The comparison covers their architecture, features, documentation, licensing, cost, complexity, and community support.

### Step 2 – Choreo Integrator

An exploration and practical evaluation of Choreo Integrator, using its Default Profile and Ballerina-based development environment.

A simple HTTP service was implemented, built, and successfully executed to verify the development environment.

See [Step 2 README](Step%202/README.md) for setup details and the practical test.

### Step 3 – ESB-Based Integration Architecture

An e-commerce integration scenario implemented using Apache Synapse, two MCP servers, and two AI agents.

The system demonstrates how customer orders can be processed through multiple services, with inventory availability checks, stock reservation, and order status updates.

See [Step 3 README](Step%203/README.md) for architecture details, setup instructions, and execution examples.

## Repository Structure

```text
.
├── Assignment-SOA.pdf
├── IT_Session17_HW_810101393.pdf
├── README.md
├── requirements.txt
│
├── Step 2/
│   ├── README.md
│   └── it_wso2_integration/
│       ├── Ballerina.toml
│       └── untitled/
│           ├── Ballerina.toml
│           ├── main.bal
│           └── ...
│
└── Step 3/
    ├── README.md
    ├── agents/
    ├── mcp_servers/
    ├── services/
    ├── shared/
    ├── esb/
    ├── scripts/
    ├── data/
    └── runtime/
```

## Technologies Used

- Apache Synapse
- Choreo Integrator Default Profile
- Ballerina
- Python
- FastAPI
- Model Context Protocol (MCP)
- REST / HTTP
- JSON

## Documentation

Each implementation stage has its own README file containing the relevant technical details and instructions.

- [Step 2 – Choreo Integrator](Step%202/README.md)
- [Step 3 – Apache Synapse Integration](Step%203/README.md)
