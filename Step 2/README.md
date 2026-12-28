# Step 2 – Choreo Integrator

## Overview

This stage explores the integration platform provided through the official Choreo Integrator website.

Choreo Integrator is part of the Choreo Labs integration platform and is presented as a successor to WSO2 integration products.

For the practical evaluation, the **Default Profile** was selected. This profile supports Ballerina-based integration development through the Visual Studio Code extension.

Unlike some other available profiles, the Default Profile can be obtained without providing a business email address.

## Tools and Requirements

- Ballerina distribution: `2201.14.2`
- Visual Studio Code
- Ballerina extension for Visual Studio Code

Official resources:

- [Choreo Integrator](https://choreolabs.com/integrator/)
- [Choreo Integrator Documentation](https://choreolabs.com/integration-platform/docs/integrator/)
- [Ballerina VS Code Extension](https://marketplace.visualstudio.com/items?itemName=wso2.Ballerina)

## Project Structure

The project was created using the Ballerina development environment.

```text
it_wso2_integration/
├── Ballerina.toml
└── untitled/
    ├── Ballerina.toml
    ├── agents.bal
    ├── automation.bal
    ├── config.bal
    ├── connections.bal
    ├── data_mappings.bal
    ├── functions.bal
    ├── main.bal
    ├── types.bal
    └── Dependencies.toml
```

The main implementation is located in `main.bal`.

## Implementation

A simple HTTP service was implemented using the `ballerina/http` module.

The service listens on port `8080` and exposes a GET resource at:

```text
/integration/status
```

The implementation returns a JSON response indicating the service status.

### Source Code

```ballerina
import ballerina/http;

service /integration on new http:Listener(8080) {

    resource function get status() returns json {
        return {
            "status": "running",
            "platform": "Choreo Integrator",
            "message": "Integration is working!"
        };
    }
}
```

## Building and Running

Open a terminal in the Ballerina package directory:

```bash
cd Step\ 2/it_wso2_integration/untitled
```

Build the project:

```bash
bal build
```

Run the application:

```bash
bal run
```

The application starts its HTTP listener on port `8080`.

## Testing

In another terminal, send an HTTP GET request:

```bash
curl -i http://localhost:8080/integration/status
```

### Expected Response

The service successfully returned:

```http
HTTP/1.1 200 OK
content-type: application/json
```

Response body:

```json
{
    "status": "running",
    "platform": "Choreo Integrator",
    "message": "Integration is working!"
}
```

The successful HTTP 200 response confirms that the project was built and executed correctly and that the HTTP endpoint was accessible.

## Conclusion

The practical experiment demonstrated the basic development and execution workflow of Choreo Integrator's Default Profile.

A Ballerina-based HTTP service was successfully implemented, compiled, and executed. Its functionality was verified through an HTTP request, which returned the expected JSON response.

This experiment focused on validating the development environment and implementing a basic HTTP endpoint. It was not intended to demonstrate a complete multi-service integration scenario.
