/**
 * Cross-Browser Voice Support
 * 
 * Works on:
 * - Chrome/Edge (Web Speech API)
 * - Firefox (Web Speech API via polyfill)
 * - Safari (Web Speech API)
 * - All browsers (MediaRecorder fallback)
 */

class VoiceManager {
    constructor() {
        this.recognition = null;
        this.mediaRecorder = null;
        this.audioChunks = [];
        this.isRecording = false;
        this.isSpeaking = false;
        this.synthesis = window.speechSynthesis;
        this.voices = [];
        this.selectedVoice = null;
        
        this._initVoices();
    }
    
    /**
     * Initialize available voices
     */
    _initVoices() {
        // Load voices
        this.voices = this.synthesis.getVoices();
        
        // Voices load asynchronously in some browsers
        this.synthesis.onvoiceschanged = () => {
            this.voices = this.synthesis.getVoices();
            console.log(`Loaded ${this.voices.length} voices`);
        };
    }
    
    /**
     * Get available voices
     */
    getVoices() {
        return this.voices.map(v => ({
            name: v.name,
            lang: v.lang,
            default: v.default
        }));
    }
    
    /**
     * Set voice by name
     */
    setVoice(name) {
        this.selectedVoice = this.voices.find(v => v.name === name);
    }
    
    /**
     * Check if speech recognition is supported
     */
    isRecognitionSupported() {
        return 'webkitSpeechRecognition' in window || 
               'SpeechRecognition' in window ||
               'MediaRecorder' in window;  // Fallback
    }
    
    /**
     * Check if speech synthesis is supported
     */
    isSynthesisSupported() {
        return 'speechSynthesis' in window;
    }
    
    /**
     * Start listening for speech
     * Uses Web Speech API if available, falls back to MediaRecorder
     */
    async startListening(onResult, onError) {
        if (this.isRecording) return;
        
        // Try Web Speech API first (Chrome, Edge, Safari)
        if ('webkitSpeechRecognition' in window || 'SpeechRecognition' in window) {
            await this._startWebSpeechRecognition(onResult, onError);
        }
        // Fallback to MediaRecorder (works everywhere)
        else if ('MediaRecorder' in window) {
            await this._startMediaRecorder(onResult, onError);
        }
        else {
            onError?.('Speech recognition not supported in this browser');
        }
    }
    
    /**
     * Web Speech API recognition (Chrome, Edge, Safari)
     */
    async _startWebSpeechRecognition(onResult, onError) {
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        this.recognition = new SpeechRecognition();
        
        this.recognition.lang = 'en-US';
        this.recognition.continuous = true;
        this.recognition.interimResults = true;
        this.recognition.maxAlternatives = 1;
        
        this.recognition.onstart = () => {
            this.isRecording = true;
            console.log('Voice recognition started');
        };
        
        this.recognition.onresult = (event) => {
            let transcript = '';
            let isFinal = false;
            
            for (let i = event.resultIndex; i < event.results.length; i++) {
                transcript += event.results[i][0].transcript;
                if (event.results[i].isFinal) {
                    isFinal = true;
                }
            }
            
            onResult?.(transcript, isFinal);
        };
        
        this.recognition.onerror = (event) => {
            console.error('Speech recognition error:', event.error);
            onError?.(event.error);
        };
        
        this.recognition.onend = () => {
            this.isRecording = false;
            console.log('Voice recognition ended');
        };
        
        this.recognition.start();
    }
    
    /**
     * MediaRecorder fallback (works in all browsers)
     */
    async _startMediaRecorder(onResult, onError) {
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            
            this.mediaRecorder = new MediaRecorder(stream);
            this.audioChunks = [];
            
            this.mediaRecorder.ondataavailable = (event) => {
                this.audioChunks.push(event.data);
            };
            
            this.mediaRecorder.onstop = async () => {
                const audioBlob = new Blob(this.audioChunks, { type: 'audio/wav' });
                
                // Send to server for transcription
                const formData = new FormData();
                formData.append('audio', audioBlob);
                
                try {
                    const response = await fetch('/api/voice/transcribe', {
                        method: 'POST',
                        body: formData
                    });
                    
                    const data = await response.json();
                    onResult?.(data.text, true);
                } catch (error) {
                    onError?.('Failed to transcribe audio');
                }
                
                // Stop all tracks
                stream.getTracks().forEach(track => track.stop());
            };
            
            this.mediaRecorder.start();
            this.isRecording = true;
            
            // Auto-stop after 30 seconds
            setTimeout(() => {
                if (this.isRecording) {
                    this.stopListening();
                }
            }, 30000);
            
        } catch (error) {
            onError?.('Failed to access microphone: ' + error.message);
        }
    }
    
    /**
     * Stop listening
     */
    stopListening() {
        if (this.recognition) {
            this.recognition.stop();
            this.recognition = null;
        }
        
        if (this.mediaRecorder && this.mediaRecorder.state === 'recording') {
            this.mediaRecorder.stop();
        }
        
        this.isRecording = false;
    }
    
    /**
     * Speak text using browser's TTS
     */
    speak(text, options = {}) {
        return new Promise((resolve, reject) => {
            if (!this.isSynthesisSupported()) {
                reject('Speech synthesis not supported');
                return;
            }
            
            // Cancel any current speech
            this.synthesis.cancel();
            
            const utterance = new SpeechSynthesisUtterance(text);
            
            // Set voice
            if (this.selectedVoice) {
                utterance.voice = this.selectedVoice;
            }
            
            // Set options
            utterance.rate = options.rate || 1.0;
            utterance.pitch = options.pitch || 1.0;
            utterance.volume = options.volume || 1.0;
            
            utterance.onstart = () => {
                this.isSpeaking = true;
            };
            
            utterance.onend = () => {
                this.isSpeaking = false;
                resolve();
            };
            
            utterance.onerror = (event) => {
                this.isSpeaking = false;
                reject(event.error);
            };
            
            this.synthesis.speak(utterance);
        });
    }
    
    /**
     * Stop speaking
     */
    stopSpeaking() {
        this.synthesis.cancel();
        this.isSpeaking = false;
    }
    
    /**
     * Get status
     */
    getStatus() {
        return {
            recognitionSupported: this.isRecognitionSupported(),
            synthesisSupported: this.isSynthesisSupported(),
            isRecording: this.isRecording,
            isSpeaking: this.isSpeaking,
            voicesCount: this.voices.length,
            selectedVoice: this.selectedVoice?.name || 'default'
        };
    }
}

// Export for use
window.VoiceManager = VoiceManager;
