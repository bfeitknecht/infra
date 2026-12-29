FROM --platform=$BUILDPLATFORM docker.io/library/golang:1.27.5-alpine AS build
WORKDIR /src
COPY go.mod go.sum ./
RUN go mod download
COPY *.go ./
ARG TARGETOS TARGETARCH
RUN CGO_ENABLED=0 GOOS=$TARGETOS GOARCH=$TARGETARCH go build -trimpath -ldflags="-s -w" -o /kms .

FROM scratch
COPY --from=build /kms /kms
USER 1000:1000
ENTRYPOINT ["/kms"]
