class SimpleVideoCall {
    constructor() {
        this.localStream = null;
        this.remoteStream = null;
        this.peerConnection = null;
        this.dataChannel = null;
        this.isCallActive = false;
        this.isInitiator = false;
        
        // Simple signaling using localStorage (for localhost demo)
        this.signalingChannel = new SignalingChannel();
        
        this.init();
    }

    async init() {
        console.log('Initializing video call...');
        this.updateStatus('Ready to start call', 'disconnected');
        
        // Listen for signaling messages
        this.signalingChannel.onMessage = this.handleSignalingMessage.bind(this);
    }

    async startVideoCall() {
        try {
            this.updateStatus('Starting video call...', 'connecting');
            
            // Get user media
            this.localStream = await navigator.mediaDevices.getUserMedia({
                video: {
                    width: { ideal: 1280 },
                    height: { ideal: 720 },
                    frameRate: { ideal: 30 }
                },
                audio: {
                    echoCancellation: true,
                    noiseSuppression: true
                }
            });

            // Display local video
            const localVideo = document.getElementById('localVideo');
            localVideo.srcObject = this.localStream;

            // Check if we're the first or second user
            const activeUsers = this.signalingChannel.getActiveUsers();
            
            if (activeUsers.length === 0) {
                // First user - wait for connection
                this.isInitiator = true;
                this.updateStatus('Waiting for another user to join...', 'connecting');
                this.signalingChannel.registerUser();
            } else {
                // Second user - connect to first user
                this.isInitiator = false;
                this.updateStatus('Connecting to other user...', 'connecting');
                this.signalingChannel.registerUser();
                await this.createPeerConnection();
                await this.initiateCall();
            }

            this.updateUI(true);

        } catch (error) {
            console.error('Error starting video call:', error);
            this.updateStatus('Error: ' + error.message, 'disconnected');
        }
    }

    async createPeerConnection() {
        // Simple STUN servers for local testing
        const configuration = {
            iceServers: [
                { urls: 'stun:stun.l.google.com:19302' },
                { urls: 'stun:stun1.l.google.com:19302' }
            ]
        };

        this.peerConnection = new RTCPeerConnection(configuration);

        // Add local stream tracks
        this.localStream.getTracks().forEach(track => {
            this.peerConnection.addTrack(track, this.localStream);
        });

        // Handle remote stream
        this.peerConnection.ontrack = (event) => {
            console.log('Received remote stream');
            this.remoteStream = event.streams[0];
            const remoteVideo = document.getElementById('remoteVideo');
            remoteVideo.srcObject = this.remoteStream;
            this.updateStatus('Connected! You can now use sign language', 'connected');
        };

        // Handle ICE candidates
        this.peerConnection.onicecandidate = (event) => {
            if (event.candidate) {
                this.signalingChannel.sendMessage({
                    type: 'ice-candidate',
                    candidate: event.candidate
                });
            }
        };

        // Handle connection state changes
        this.peerConnection.onconnectionstatechange = () => {
            console.log('Connection state:', this.peerConnection.connectionState);
            
            switch (this.peerConnection.connectionState) {
                case 'connected':
                    this.updateStatus('Connected! You can now use sign language', 'connected');
                    this.isCallActive = true;
                    break;
                case 'disconnected':
                case 'failed':
                    this.updateStatus('Connection lost', 'disconnected');
                    this.cleanup();
                    break;
                case 'closed':
                    this.updateStatus('Call ended', 'disconnected');
                    this.cleanup();
                    break;
            }
        };

        // Create data channel for future features
        this.dataChannel = this.peerConnection.createDataChannel('signLanguageData');
        this.setupDataChannel();
    }

    setupDataChannel() {
        this.dataChannel.onopen = () => {
            console.log('Data channel opened');
        };

        this.dataChannel.onmessage = (event) => {
            console.log('Received data:', event.data);
            // You can use this for sending sign language detection results
        };

        this.peerConnection.ondatachannel = (event) => {
            const channel = event.channel;
            channel.onmessage = (event) => {
                console.log('Received data:', event.data);
            };
        };
    }

    async initiateCall() {
        try {
            // Create offer
            const offer = await this.peerConnection.createOffer();
            await this.peerConnection.setLocalDescription(offer);

            // Send offer to other user
            this.signalingChannel.sendMessage({
                type: 'offer',
                offer: offer
            });

        } catch (error) {
            console.error('Error creating offer:', error);
            this.updateStatus('Error creating call', 'disconnected');
        }
    }

    async handleSignalingMessage(message) {
        try {
            if (!this.peerConnection && (message.type === 'offer' || message.type === 'answer')) {
                await this.createPeerConnection();
            }

            switch (message.type) {
                case 'offer':
                    await this.handleOffer(message.offer);
                    break;
                case 'answer':
                    await this.handleAnswer(message.answer);
                    break;
                case 'ice-candidate':
                    await this.handleIceCandidate(message.candidate);
                    break;
                case 'user-joined':
                    if (this.isInitiator && !this.isCallActive) {
                        this.updateStatus('User joined! Connecting...', 'connecting');
                        await this.createPeerConnection();
                        await this.initiateCall();
                    }
                    break;
            }
        } catch (error) {
            console.error('Error handling signaling message:', error);
        }
    }

    async handleOffer(offer) {
        await this.peerConnection.setRemoteDescription(offer);
        
        // Create answer
        const answer = await this.peerConnection.createAnswer();
        await this.peerConnection.setLocalDescription(answer);

        // Send answer back
        this.signalingChannel.sendMessage({
            type: 'answer',
            answer: answer
        });

        this.updateStatus('Call connected!', 'connected');
        this.isCallActive = true;
        this.updateUI(true);
    }

    async handleAnswer(answer) {
        await this.peerConnection.setRemoteDescription(answer);
        this.updateStatus('Call connected!', 'connected');
        this.isCallActive = true;
    }

    async handleIceCandidate(candidate) {
        if (this.peerConnection) {
            await this.peerConnection.addIceCandidate(candidate);
        }
    }

    endVideoCall() {
        this.cleanup();
        this.updateStatus('Call ended', 'disconnected');
        this.updateUI(false);
        
        // Notify other user
        this.signalingChannel.sendMessage({
            type: 'call-ended'
        });
    }

    cleanup() {
        if (this.peerConnection) {
            this.peerConnection.close();
            this.peerConnection = null;
        }

        if (this.localStream) {
            this.localStream.getTracks().forEach(track => track.stop());
        }

        const remoteVideo = document.getElementById('remoteVideo');
        remoteVideo.srcObject = null;

        this.isCallActive = false;
        this.dataChannel = null;
    }

    toggleVideo() {
        if (this.localStream) {
            const videoTrack = this.localStream.getVideoTracks()[0];
            if (videoTrack) {
                videoTrack.enabled = !videoTrack.enabled;
                const button = document.getElementById('toggleVideoBtn');
                button.textContent = videoTrack.enabled ? 'Video Off' : 'Video On';
            }
        }
    }

    toggleAudio() {
        if (this.localStream) {
            const audioTrack = this.localStream.getAudioTracks()[0];
            if (audioTrack) {
                audioTrack.enabled = !audioTrack.enabled;
                const button = document.getElementById('toggleAudioBtn');
                button.textContent = audioTrack.enabled ? 'Mute' : 'Unmute';
            }
        }
    }

    updateStatus(message, type) {
        const statusElement = document.getElementById('connectionStatus');
        statusElement.textContent = message;
        statusElement.className = `connection-status ${type}`;
    }

    updateUI(callActive) {
        document.getElementById('startBtn').disabled = callActive;
        document.getElementById('endBtn').disabled = !callActive;
    }
}

// Simple signaling using localStorage (works for localhost)
class SignalingChannel {
    constructor() {
        this.userId = 'user-' + Math.random().toString(36).substr(2, 9);
        this.onMessage = null;
        this.setupSignaling();
    }

    setupSignaling() {
        // Listen for storage events (cross-tab communication)
        window.addEventListener('storage', (event) => {
            if (event.key === 'video-call-signaling' && event.newValue) {
                const message = JSON.parse(event.newValue);
                
                // Don't process our own messages
                if (message.senderId !== this.userId) {
                    if (this.onMessage) {
                        this.onMessage(message);
                    }
                }
            }
        });

        // Also listen for messages in the same tab
        window.addEventListener('video-call-message', (event) => {
            if (event.detail.senderId !== this.userId && this.onMessage) {
                this.onMessage(event.detail);
            }
        });

        // Clean up old messages periodically
        setInterval(() => {
            localStorage.removeItem('video-call-signaling');
        }, 5000);
    }

    sendMessage(message) {
        message.senderId = this.userId;
        message.timestamp = Date.now();
        
        // Store in localStorage (works across tabs)
        localStorage.setItem('video-call-signaling', JSON.stringify(message));
        
        // Also dispatch event for same-tab communication
        window.dispatchEvent(new CustomEvent('video-call-message', { detail: message }));
        
        // Trigger storage event manually for same tab
        window.dispatchEvent(new StorageEvent('storage', {
            key: 'video-call-signaling',
            newValue: JSON.stringify(message)
        }));
    }

    registerUser() {
        const users = JSON.parse(localStorage.getItem('video-call-users') || '[]');
        if (!users.includes(this.userId)) {
            users.push(this.userId);
            localStorage.setItem('video-call-users', JSON.stringify(users));
            
            // Notify other users
            if (users.length > 1) {
                this.sendMessage({ type: 'user-joined' });
            }
        }
    }

    getActiveUsers() {
        return JSON.parse(localStorage.getItem('video-call-users') || '[]');
    }
}

// Global instance
let videoCall;

window.addEventListener('load', () => {
    videoCall = new SimpleVideoCall();
});

// Global functions for HTML buttons
function startVideoCall() {
    videoCall.startVideoCall();
}

function endVideoCall() {
    videoCall.endVideoCall();
}

function toggleVideo() {
    videoCall.toggleVideo();
}

function toggleAudio() {
    videoCall.toggleAudio();
}