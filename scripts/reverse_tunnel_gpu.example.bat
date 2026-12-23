@echo off
title Xuxingjiu GPU Reverse Tunnel Template
echo ============================================================
echo   Encrypted Reverse Tunnel -> ^<SSH_ALIAS^>
echo ============================================================
echo.
echo Forward mappings (remote loopback ONLY, never exposed):
echo   remote 127.0.0.1:18188 -^> local 127.0.0.1:8188 (ComfyUI)
echo   remote 127.0.0.1:19880 -^> local 127.0.0.1:9880 (GPT-SoVITS)
echo.
echo Replace ^<SSH_ALIAS^> below with your own SSH host alias before use.
echo Press Ctrl+C or close this window to disconnect.
echo Make sure local proxy (if needed) and GPU services are started.
echo.
"C:\WINDOWS\System32\OpenSSH\ssh.exe" -N -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 -o ServerAliveCountMax=3 -R 127.0.0.1:18188:127.0.0.1:8188 -R 127.0.0.1:19880:127.0.0.1:9880 ^<SSH_ALIAS^>
echo.
echo Tunnel disconnected.
pause
