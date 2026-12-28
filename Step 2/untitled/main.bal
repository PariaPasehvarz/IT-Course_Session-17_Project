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