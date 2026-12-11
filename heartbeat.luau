-- Heartbeat do Rejoin Desk
-- URL e chave são preenchidas pelo servidor local ao copiar o script.

local CONFIG = {
    url = "__HEARTBEAT_URL__",
    key = "__HEARTBEAT_KEY__",

    heartbeatInterval = 5,
    requestTimeout = 8,
    maxNetworkBackoff = 60,
    networkJitter = 0.25,

    readyDelay = 10,
    teleportTimeout = 30,
    retryBaseDelay = 15,
    retryLongDelay = 60,
    retryLongAfter = 3,
    maxAttemptsPerJob = 5,
    jobBlacklistDuration = 300,
    retryCooldown = 2,

    showStatus = false,
    logInterval = 15,
}

local function validateConfig()
    assert(type(CONFIG.url) == "string" and CONFIG.url:match("^https?://"), "Rejoin Desk: URL inválida")
    assert(type(CONFIG.key) == "string" and CONFIG.key ~= "", "Rejoin Desk: chave inválida")
    assert(CONFIG.heartbeatInterval > 0 and CONFIG.requestTimeout > 0, "Rejoin Desk: intervalos inválidos")
    assert(CONFIG.maxAttemptsPerJob >= 1, "Rejoin Desk: limite de tentativas inválido")
end
validateConfig()

local Players = game:GetService("Players")
local HttpService = game:GetService("HttpService")
local TeleportService = game:GetService("TeleportService")
local CoreGui = game:GetService("CoreGui")

local player = Players.LocalPlayer
local env = (getgenv and getgenv()) or _G
local send = request or http_request or (syn and syn.request)
local fpsCap = setfpscap

assert(player, "Rejoin Desk: jogador local indisponível")
assert(type(send) == "function", "Rejoin Desk: executor sem suporte HTTP")

local previousState = env.RejoinDeskHeartbeatState
if type(previousState) == "table" and type(previousState.stop) == "function" then
    pcall(previousState.stop)
end

local session = HttpService:GenerateGUID(false)
local state = {
    running = true,
    connections = {},
    moving = false,
    targetJob = "",
    failedJob = "",
    attempts = {},
    blacklist = {},
    nextMove = 0,
    moveStarted = 0,
    readySince = nil,
    networkFailures = 0,
    nextNetworkAt = 0,
    nextHeartbeatAt = 0,
    lastLogAt = 0,
    lastNetworkError = nil,
    lastResponseAt = nil,
    statusText = "Iniciando",
    appliedFps = nil,
    gui = nil,
}
env.RejoinDeskHeartbeat = session
env.RejoinDeskHeartbeatState = state

local function currentSession()
    return state.running
        and env.RejoinDeskHeartbeat == session
        and env.RejoinDeskHeartbeatState == state
end

local function disconnectAll()
    for _, connection in ipairs(state.connections) do
        pcall(function() connection:Disconnect() end)
    end
    table.clear(state.connections)
end

local function stop()
    if not state.running then return end
    state.running = false
    disconnectAll()
    if state.gui then
        pcall(function() state.gui:Destroy() end)
        state.gui = nil
    end
    if env.RejoinDeskHeartbeatState == state then env.RejoinDeskHeartbeatState = nil end
    if env.RejoinDeskHeartbeat == session then env.RejoinDeskHeartbeat = nil end
end
state.stop = stop

local function logLimited(message)
    local now = os.clock()
    if now - state.lastLogAt >= CONFIG.logInterval then
        state.lastLogAt = now
        warn("Rejoin Desk: " .. tostring(message))
    end
end

local function characterReady()
    if not player or player.Parent ~= Players or not game:IsLoaded() then return false end
    local character = player.Character
    return character ~= nil
        and character.Parent ~= nil
        and character:FindFirstChild("HumanoidRootPart") ~= nil
end

local function readErrorCode()
    local ok, result = pcall(function()
        local gui = CoreGui:FindFirstChild("RobloxPromptGui")
        local prompt = gui and gui:FindFirstChild("ErrorPrompt", true)
        if not prompt or (prompt:IsA("GuiObject") and not prompt.Visible) then return nil end

        local parts = {}
        if prompt:IsA("TextLabel") then table.insert(parts, prompt.Text) end
        for _, item in ipairs(prompt:GetDescendants()) do
            if item:IsA("TextLabel") then table.insert(parts, item.Text) end
        end
        local text = table.concat(parts, " "):lower()
        local value = text:match("error%s*code%s*[:#]?%s*[%[%(%s]*(%d+)")
            or text:match("código%s+de%s+erro%s*[:#]?%s*[%[%(%s]*(%d+)")
            or text:match("código%s*[:#]?%s*[%[%(%s]*(%d+)")
        local code = tonumber(value)
        local knownCodes = {[277] = true, [279] = true, [273] = true, [769] = true, [770] = true, [771] = true, [773] = true}
        return knownCodes[code] and code or nil
    end)
    return ok and result or nil
end

local function requestWithTimeout(options)
    local finished = Instance.new("BindableEvent")
    local done, requestOk, response = false, false, nil

    task.spawn(function()
        local ok, result = pcall(send, options)
        if not done then
            requestOk, response, done = ok, result, true
            finished:Fire()
        end
    end)

    task.delay(CONFIG.requestTimeout, function()
        if not done then
            requestOk, response, done = false, "timeout", true
            finished:Fire()
        end
    end)

    if not done then finished.Event:Wait() end
    finished:Destroy()
    return requestOk, response
end

local function retryDelay(attempt)
    return attempt >= CONFIG.retryLongAfter and CONFIG.retryLongDelay or CONFIG.retryBaseDelay
end

local function moveFailed(reason)
    if not state.moving then return end
    local jobId = state.targetJob
    state.moving = false
    state.targetJob = ""
    state.failedJob = jobId

    local attempt = (state.attempts[jobId] or 0) + 1
    state.attempts[jobId] = attempt
    if attempt >= CONFIG.maxAttemptsPerJob then
        state.blacklist[jobId] = os.clock() + CONFIG.jobBlacklistDuration
        state.attempts[jobId] = 0
        -- Bloqueia apenas este servidor; outros destinos podem ser tentados após a pausa base.
        state.nextMove = os.clock() + CONFIG.retryBaseDelay
        state.statusText = "Destino temporariamente bloqueado"
    else
        state.nextMove = os.clock() + retryDelay(attempt)
        state.statusText = "Teleporte falhou; aguardando retry"
    end
    logLimited(("teleporte para %s falhou: %s"):format(tostring(jobId), tostring(reason)))
end

table.insert(state.connections, TeleportService.TeleportInitFailed:Connect(function(who, result, message)
    if who == player and state.moving and currentSession() then
        moveFailed(message or result)
    end
end))

table.insert(state.connections, player.OnTeleport:Connect(function(teleportState)
    if teleportState == Enum.TeleportState.Failed and state.moving and currentSession() then
        moveFailed("TeleportState.Failed")
    end
end))

local function updateStatus()
    if not state.gui then return end
    local label = state.gui:FindFirstChild("Status")
    if not label then return end
    local responseAge = state.lastResponseAt
        and ("%ds"):format(math.floor(os.clock() - state.lastResponseAt))
        or "nunca"
    local nextRetry = state.moving
        and ("teleporte: " .. state.targetJob)
        or ("%ds"):format(math.max(0, math.ceil(state.nextMove - os.clock())))
    label.Text = ("Rejoin Desk • %s\nÚltima resposta: %s\nRetry: %s"):format(
        state.statusText, responseAge, nextRetry
    )
end

local function createStatus()
    if not CONFIG.showStatus then return end
    local ok, gui = pcall(function()
        local screen = Instance.new("ScreenGui")
        screen.Name = "RejoinDeskHeartbeatStatus"
        screen.ResetOnSpawn = false
        screen.Parent = CoreGui

        local label = Instance.new("TextLabel")
        label.Name = "Status"
        label.AnchorPoint = Vector2.new(1, 0)
        label.Position = UDim2.new(1, -12, 0, 12)
        label.Size = UDim2.fromOffset(270, 64)
        label.BackgroundColor3 = Color3.fromRGB(24, 27, 33)
        label.BackgroundTransparency = 0.12
        label.BorderSizePixel = 0
        label.Font = Enum.Font.Gotham
        label.TextColor3 = Color3.fromRGB(235, 239, 245)
        label.TextSize = 13
        label.TextXAlignment = Enum.TextXAlignment.Left
        label.TextYAlignment = Enum.TextYAlignment.Center
        label.Parent = screen
        local padding = Instance.new("UIPadding")
        padding.PaddingLeft = UDim.new(0, 10)
        padding.Parent = label
        return screen
    end)
    if ok then state.gui = gui else logLimited("interface de status indisponível") end
end

local function startTeleport(move, ready)
    if not ready or state.moving or os.clock() < state.nextMove then return end
    if type(move) ~= "table"
        or type(move.placeId) ~= "number"
        or type(move.jobId) ~= "string"
        or move.jobId == ""
        or move.placeId ~= game.PlaceId
        or move.jobId == game.JobId then
        return
    end

    local now = os.clock()
    local blockedUntil = state.blacklist[move.jobId]
    if blockedUntil and blockedUntil > now then return end
    if blockedUntil then
        state.blacklist[move.jobId] = nil
        state.attempts[move.jobId] = 0
    end
    if (state.attempts[move.jobId] or 0) >= CONFIG.maxAttemptsPerJob then
        state.blacklist[move.jobId] = now + CONFIG.jobBlacklistDuration
        return
    end

    state.targetJob = move.jobId
    state.moving = true
    state.moveStarted = now
    state.nextMove = now + CONFIG.retryCooldown
    state.failedJob = ""
    state.statusText = "Solicitando teleporte"

    local ok, err = pcall(function()
        TeleportService:TeleportToPlaceInstance(move.placeId, move.jobId, player)
    end)
    if not ok then moveFailed(err) end
end

local function applyResponse(data, ready)
    if type(data) ~= "table" then return end

    if type(data.fps) == "number" and data.fps >= 1 and data.fps <= 240
        and type(fpsCap) == "function" and state.appliedFps ~= data.fps then
        if pcall(fpsCap, math.floor(data.fps)) then
            state.appliedFps = math.floor(data.fps)
        end
    end
    startTeleport(data.relocate, ready)
end

local function sendHeartbeat(ready)
    local now = os.clock()
    if now < state.nextNetworkAt or now < state.nextHeartbeatAt then return end

    local payload = {
        userId = player.UserId,
        placeId = game.PlaceId,
        jobId = game.JobId,
        session = session,
        readyForBlock = ready,
        failedJobId = state.failedJob,
        errorCode = readErrorCode(),
        fpsSupported = type(fpsCap) == "function",
        retryIn = state.moving
            and math.max(0, CONFIG.teleportTimeout - (now - state.moveStarted))
            or math.max(0, state.nextMove - now),
    }

    local encoded, body = pcall(function() return HttpService:JSONEncode(payload) end)
    if not encoded then
        state.nextHeartbeatAt = os.clock() + CONFIG.heartbeatInterval
        logLimited("não foi possível codificar o heartbeat")
        return
    end

    local ok, response = requestWithTimeout({
        Url = CONFIG.url,
        Method = "POST",
        Headers = {
            ["Content-Type"] = "application/json",
            ["X-Heartbeat-Key"] = CONFIG.key,
        },
        Body = body,
        Timeout = CONFIG.requestTimeout,
    })

    if not currentSession() then return end
    local status = ok and type(response) == "table" and tonumber(response.StatusCode)
    local completedAt = os.clock()
    state.nextHeartbeatAt = completedAt + CONFIG.heartbeatInterval
    if not ok or status ~= 200 then
        state.networkFailures += 1
        local exponent = math.min(state.networkFailures - 1, 8)
        local delay = math.min(CONFIG.heartbeatInterval * (2 ^ exponent), CONFIG.maxNetworkBackoff)
        state.nextNetworkAt = completedAt + delay + delay * CONFIG.networkJitter * math.random()
        state.statusText = "Servidor local indisponível"
        local reason = not ok and response or ("HTTP " .. tostring(status or "sem status"))
        if state.lastNetworkError ~= tostring(reason) then
            state.lastNetworkError = tostring(reason)
            logLimited(reason)
        end
        return
    end

    state.networkFailures = 0
    state.nextNetworkAt = 0
    state.lastNetworkError = nil
    state.lastResponseAt = os.clock()
    state.statusText = "Conectado"

    local decoded, data = pcall(function()
        return HttpService:JSONDecode(response.Body or "")
    end)
    if not decoded or type(data) ~= "table" then
        state.statusText = "Resposta JSON inválida"
        logLimited("resposta JSON inválida")
        return
    end
    applyResponse(data, ready)
end

createStatus()
task.spawn(function()
    while currentSession() do
        local now = os.clock()
        if characterReady() then
            state.readySince = state.readySince or now
        else
            state.readySince = nil
        end

        local ready = state.readySince ~= nil and now - state.readySince >= CONFIG.readyDelay
        if state.moving and now - state.moveStarted >= CONFIG.teleportTimeout then
            moveFailed("timeout")
        end

        sendHeartbeat(ready)
        updateStatus()
        task.wait(math.min(CONFIG.heartbeatInterval, 1))
    end
    stop()
end)

