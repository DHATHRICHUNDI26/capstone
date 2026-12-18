import { test, expect } from "@playwright/test";

// Match API requests regardless of whether the frontend uses localhost
// or 127.0.0.1.
const API_URL = "**/api/v1";

const adminUser = {
  id: "admin-001",
  email: "admin@example.com",
  full_name: "Test Admin",
  role: "Admin",
};

const aiUsageResponse = {
  summary: {
    total_requests: 2,
    successful_requests: 1,
    failed_requests: 1,
    input_tokens: 100,
    output_tokens: 50,
    total_tokens: 150,
    average_latency_ms: 250,
  },
  by_model: [],
  by_operation: [],
  items: [
    {
      id: "usage-001",
      user_id: "admin-001",
      model_name: "gemini-test-model",
      operation: "answer_generation",
      input_tokens: 100,
      output_tokens: 50,
      total_tokens: 150,
      latency_ms: 250,
      status: "success",
      created_at: "2026-12-18T10:00:00Z",
    },
  ],
  total: 1,
  page: 1,
  page_size: 20,
  total_pages: 1,
  cost_tracking_configured: false,
};

const auditResponse = {
  items: [
    {
      id: "audit-001",
      user_id: "admin-001",
      action: "document_uploaded",
      entity_type: "document",
      entity_id: "doc-001",
      details: { filename: "policy.pdf" },
      ip_address: "127.0.0.1",
      created_at: "2026-12-18T10:00:00Z",
    },
  ],
  total: 1,
  page: 1,
  page_size: 20,
  total_pages: 1,
};

const processingResponse = {
  items: [
    {
      id: "processing-001",
      document_id: "doc-001",
      document_title: "HR Policy",
      original_filename: "hr-policy.pdf",
      attempt_number: 1,
      status: "completed",
      started_at: "2026-12-18T10:00:00Z",
      completed_at: "2026-12-18T10:01:00Z",
      error_message: null,
    },
  ],
  total: 1,
  page: 1,
  page_size: 20,
  total_pages: 1,
};

const corsHeaders = {
  "Access-Control-Allow-Origin": "http://127.0.0.1:5173",
  "Access-Control-Allow-Methods": "GET, POST, PUT, PATCH, DELETE, OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type, Authorization",
};

async function mockAdminSession(page) {
  // Handle CORS preflight requests.
  await page.route(`${API_URL}/**`, async (route) => {
    if (route.request().method() === "OPTIONS") {
      await route.fulfill({
        status: 204,
        headers: corsHeaders,
      });
      return;
    }

    await route.continue();
  });

  // Mock login endpoint.
  await page.route(`${API_URL}/auth/login`, async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      headers: corsHeaders,
      body: JSON.stringify({
        access_token: "playwright-test-token",
        token_type: "bearer",
      }),
    });
  });

  // Mock authenticated user endpoint.
  await page.route(`${API_URL}/auth/me`, async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      headers: corsHeaders,
      body: JSON.stringify(adminUser),
    });
  });

  // Mock admin logs endpoints.
  await page.route(`${API_URL}/admin/**`, async (route) => {
    const url = new URL(route.request().url());

    let response;

    if (url.pathname.endsWith("/ai-usage")) {
      response = aiUsageResponse;
    } else if (url.pathname.endsWith("/audit-logs")) {
      response = auditResponse;
    } else if (url.pathname.endsWith("/document-processing-logs")) {
      response = processingResponse;
    } else {
      await route.fulfill({
        status: 404,
        headers: corsHeaders,
      });
      return;
    }

    await route.fulfill({
      status: 200,
      contentType: "application/json",
      headers: corsHeaders,
      body: JSON.stringify(response),
    });
  });
}

// Shared admin login helper.
// Wait for authenticated admin navigation before continuing.
async function loginAsAdmin(page) {
  await page.goto("/login");

  await page.getByLabel("Email").fill("admin@example.com");
  await page.getByLabel("Password").fill("test-password");

  await page.getByRole("button", { name: "Sign In" }).click();

  await expect(
    page.getByRole("link", { name: "Admin Logs" }),
  ).toBeVisible();
}

test.describe("Admin Logs", () => {
  test("admin can open Admin Logs and view AI usage", async ({ page }) => {
    await mockAdminSession(page);

    await loginAsAdmin(page);

    await page.getByRole("link", { name: "Admin Logs" }).click();

    await expect(
      page.getByRole("heading", { name: "Admin Logs" }),
    ).toBeVisible();

    await expect(page.getByText("gemini-test-model")).toBeVisible();
    await expect(page.getByText("Usage Summary")).toBeVisible();
  });

  test("admin can view Audit Logs", async ({ page }) => {
    await mockAdminSession(page);

    await loginAsAdmin(page);

    await page.goto("/admin/logs");

    await page.getByRole("tab", { name: "Audit Logs" }).click();

    await expect(page.getByText("document_uploaded")).toBeVisible();

    // Expand the collapsed audit details.
    await page.getByText("View details").click();

    await expect(page.getByText("policy.pdf")).toBeVisible();
  });

  test("admin can view Document Processing Logs", async ({ page }) => {
    await mockAdminSession(page);

    await loginAsAdmin(page);

    await page.goto("/admin/logs");

    await page
      .getByRole("tab", { name: "Document Processing" })
      .click();

    await expect(page.getByText("HR Policy")).toBeVisible();
    await expect(page.getByText("hr-policy.pdf")).toBeVisible();
  });
});