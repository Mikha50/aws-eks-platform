{{- define "eks-app.name" -}}
{{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{- define "eks-app.fullname" -}}
{{- printf "%s-%s" .Release.Name (include "eks-app.name" .) | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{- define "eks-app.labels" -}}
app.kubernetes.io/name: {{ include "eks-app.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end -}}
