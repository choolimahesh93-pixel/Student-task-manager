pipeline {
    agent any

    environment {
        IMAGE_NAME = 'student-task-manager'
        CONTAINER_NAME = 'student-task-manager'
        // Ensure Homebrew and Docker Desktop CLI binaries are on PATH for non-interactive Jenkins shells on macOS
        'PATH+MAC_TOOLS' = '/opt/homebrew/bin:/usr/local/bin:/Applications/Docker.app/Contents/Resources/bin'
        // Override APP_HEALTH_URL to http://host.docker.internal:5000/health if Jenkins itself runs inside a Docker container
        APP_HEALTH_URL = 'http://localhost:5000/health'
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Install and Test') {
            steps {
                sh '''
                    set -e
                    python3 -m venv .venv
                    . .venv/bin/activate
                    python -m pip install --upgrade pip
                    pip install -r requirements.txt
                    pytest -q
                '''
            }
        }

        stage('Build Docker Image') {
            steps {
                sh 'docker build -t "${IMAGE_NAME}:local" .'
            }
        }

        stage('Deploy Locally') {
            steps {
                sh 'docker compose up -d --build'
            }
        }

        stage('Verify Deployment') {
            steps {
                sh '''
                    for i in 1 2 3 4 5 6 7 8 9 10; do
                      if curl -fsS "${APP_HEALTH_URL}"; then
                        echo ""
                        echo "Health check passed!"
                        exit 0
                      fi
                      sleep 2
                    done
                    echo "Health check failed at ${APP_HEALTH_URL}"
                    exit 1
                '''
            }
        }
    }

    post {
        failure {
            echo 'Pipeline failed. Check the stage logs above (tests must pass before deployment).'
        }
    }
}
