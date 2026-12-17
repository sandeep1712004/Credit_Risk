
/**
 * CrediScore - API Client
 * Frontend: HTML, CSS, Vanilla JavaScript
 * Backend: FastAPI
 */

// ==========================================
// 1. CONFIGURATION
// ==========================================

const API_BASE_URL =
    window.CREDISCORE_API_URL || "http://127.0.0.1:8000";

const REQUEST_TIMEOUT = 15000;

const tokenStore = window.sessionStorage;


// ==========================================
// 2. API CLIENT
// ==========================================

const api = {

    // --------------------------------------
    // Authentication management
    // --------------------------------------

    token() {
        return tokenStore.getItem("crediscore_token");
    },

    setToken(token) {
        if (!token) {
            throw new Error("Invalid authentication token");
        }

        tokenStore.setItem("crediscore_token", token);
    },

    clearToken() {
        tokenStore.removeItem("crediscore_token");
        tokenStore.removeItem("crediscore_user");
    },


    // --------------------------------------
    // Centralized HTTP request
    // --------------------------------------

    async request(method, path, {
        body,
        auth = true,
        headers = {},
        timeout = REQUEST_TIMEOUT
    } = {}) {

        // Validate API path
        if (typeof path !== "string" || !path.startsWith("/")) {
            throw new Error("Invalid API endpoint");
        }

        // Prepare headers
        const requestHeaders = {
            Accept: "application/json",
            ...headers
        };

        const controller = new AbortController();

        const timeoutId = setTimeout(() => {
            controller.abort();
        }, timeout);

        const options = {
            method,
            headers: requestHeaders,
            signal: controller.signal
        };

        // Attach JSON body
        if (body !== undefined) {

            requestHeaders["Content-Type"] = "application/json";

            options.body = JSON.stringify(body);
        }

        // Attach JWT token
        const token = this.token();

        if (auth && token) {
            requestHeaders.Authorization = `Bearer ${token}`;
        }

        let response;

        try {

            // Send request
            response = await fetch(
                `${API_BASE_URL}${path}`,
                options
            );

        } catch (error) {

            if (error.name === "AbortError") {
                throw new Error(
                    "Request timed out. Please try again."
                );
            }

            throw new Error(
                "Unable to connect to CrediScore API. " +
                "Check whether the backend is running."
            );

        } finally {

            clearTimeout(timeoutId);
        }


        // ==================================
        // 3. RESPONSE HANDLING
        // ==================================

        // No content
        if (response.status === 204) {
            return null;
        }

        const contentType =
            response.headers.get("content-type") || "";

        let data;

        try {

            data = contentType.includes("application/json")
                ? await response.json()
                : await response.text();

        } catch {

            throw new Error(
                "Unable to parse server response."
            );
        }


        // ==================================
        // 4. ERROR HANDLING
        // ==================================

        if (!response.ok) {

            // Unauthorized request
            if (response.status === 401 && auth) {

                this.clearToken();

                if (
                    !window.location.pathname.endsWith("login.html")
                ) {
                    window.location.href = "login.html";
                }
            }

            let message;

            if (typeof data === "string") {

                message = data;

            } else if (Array.isArray(data.detail)) {

                message = data.detail
                    .map(issue => {

                        const field =
                            issue.loc?.at(-1) || "input";

                        return `${field}: ${issue.msg}`;
                    })
                    .join("; ");

            } else {

                message =
                    data.detail ||
                    data.message ||
                    `Request failed (${response.status})`;
            }

            const error = new Error(message);

            error.status = response.status;
            error.payload = data;

            throw error;
        }

        return data;
    },


    // ======================================
    // 5. HTTP METHODS
    // ======================================

    get(path, options = {}) {

        return this.request("GET", path, options);
    },

    post(path, body, options = {}) {

        return this.request("POST", path, {
            ...options,
            body
        });
    },

    put(path, body, options = {}) {

        return this.request("PUT", path, {
            ...options,
            body
        });
    },

    patch(path, body, options = {}) {

        return this.request("PATCH", path, {
            ...options,
            body
        });
    },

    delete(path, options = {}) {

        return this.request("DELETE", path, options);
    }

};


// ==========================================
// 6. GLOBAL EXPORT
// ==========================================

window.api = api;
window.API_BASE_URL = API_BASE_URL;
