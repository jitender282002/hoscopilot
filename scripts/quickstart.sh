#!/bin/bash
# Quick Start Script for Observability Implementation
# This script helps you get started with the observability automation tools

set -e

echo "🚀 Observability Implementation - Quick Start"
echo "=============================================="
echo ""

# Check if we're in the right directory
if [ ! -d "app/application" ]; then
    echo "❌ Error: Please run this script from the project root directory"
    echo "   Expected: /Users/mobcoderid-226/Documents/acuron/acuron.ai/be/acuron-be"
    exit 1
fi

# Function to show menu
show_menu() {
    echo ""
    echo "What would you like to do?"
    echo ""
    echo "1) 📊 View current status report"
    echo "2) 📋 List all files needing observability"
    echo "3) 📝 Generate templates for all files"
    echo "4) 🔨 Create batch processing script"
    echo "5) ✅ Validate a specific file"
    echo "6) 🚀 Process a specific file (automated)"
    echo "7) 📖 View documentation"
    echo "8) ❌ Exit"
    echo ""
    read -p "Enter your choice (1-8): " choice
    echo ""
}

# Function to validate file path
validate_file() {
    read -p "Enter file path (relative to app/application): " filepath
    full_path="app/application/$filepath"
    
    if [ ! -f "$full_path" ]; then
        echo "❌ File not found: $full_path"
        return 1
    fi
    
    echo "$full_path"
}

# Main loop
while true; do
    show_menu
    
    case $choice in
        1)
            echo "📊 Generating status report..."
            echo ""
            python scripts/validate_observability.py --report
            ;;
        2)
            echo "📋 Listing files needing observability..."
            echo ""
            python scripts/generate_observability_code.py --list-files
            ;;
        3)
            echo "📝 Generating templates..."
            echo ""
            python scripts/generate_observability_code.py --generate-all
            echo ""
            echo "✅ Templates generated in observability_templates/ directory"
            echo "   View them with: ls -R observability_templates/"
            ;;
        4)
            echo "🔨 Creating batch processing script..."
            echo ""
            python scripts/generate_observability_code.py --create-batch-script
            echo ""
            echo "✅ Batch script created: scripts/batch_add_observability.sh"
            echo "   Review it with: cat scripts/batch_add_observability.sh"
            echo "   Run it with: ./scripts/batch_add_observability.sh"
            ;;
        5)
            echo "✅ Validate a specific file"
            echo ""
            filepath=$(validate_file)
            if [ $? -eq 0 ]; then
                python scripts/validate_observability.py "$filepath"
            fi
            ;;
        6)
            echo "🚀 Process a specific file"
            echo ""
            filepath=$(validate_file)
            if [ $? -eq 0 ]; then
                echo ""
                read -p "⚠️  This will modify the file. Continue? (y/n): " confirm
                if [ "$confirm" = "y" ]; then
                    python scripts/add_observability.py "$filepath"
                else
                    echo "Cancelled."
                fi
            fi
            ;;
        7)
            echo "📖 Documentation"
            echo ""
            echo "Available documentation:"
            echo "  - scripts/README.md - Detailed script documentation"
            echo "  - OBSERVABILITY_AUTOMATION_SUMMARY.md - Complete overview"
            echo "  - observability_checklist.md - Implementation checklist"
            echo ""
            read -p "Which would you like to view? (1/2/3): " doc_choice
            case $doc_choice in
                1) less scripts/README.md ;;
                2) less OBSERVABILITY_AUTOMATION_SUMMARY.md ;;
                3) less observability_checklist.md ;;
            esac
            ;;
        8)
            echo "👋 Goodbye!"
            exit 0
            ;;
        *)
            echo "❌ Invalid choice. Please enter 1-8."
            ;;
    esac
    
    echo ""
    read -p "Press Enter to continue..."
done
