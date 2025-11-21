# Test the login endpoint with curl
$body = @{
    username = "testuser"
    password = "testpass123"
    remember_me = $false
} | ConvertTo-Json

Write-Host "Testing login endpoint..."
Write-Host "Request body: $body"
Write-Host ""

try {
    $response = Invoke-WebRequest -Uri "http://localhost:8000/api/token/" `
        -Method POST `
        -Body $body `
        -ContentType "application/json" `
        -Headers @{"X-Requested-With"="XMLHttpRequest"} `
        -UseBasicParsing

    Write-Host "Login successful!"
    Write-Host "Status Code: $($response.StatusCode)"
    Write-Host "Response:"
    Write-Host $response.Content
} catch {
    Write-Host "Login failed!"
    Write-Host "Status Code: $($_.Exception.Response.StatusCode.value__)"
    Write-Host "Error: $($_.Exception.Message)"
    if ($_.Exception.Response) {
        $reader = New-Object System.IO.StreamReader($_.Exception.Response.GetResponseStream())
        $responseBody = $reader.ReadToEnd()
        Write-Host "Response Body:"
        Write-Host $responseBody
    }
}
